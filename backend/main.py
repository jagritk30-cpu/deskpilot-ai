import asyncio
import hashlib
import json
import logging
import os
import secrets
import time
from collections import Counter, defaultdict, deque
from typing import Literal
from uuid import UUID, uuid4

import jwt
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from backend.agents.graph import graph
from backend.auth import sign, verify
from backend.db import engine, one, rows
from backend.gemini import ProviderError
from backend.providers import MODE, provider_status
from backend.security import clean, normalize, redact
from backend.tools import execute

app = FastAPI(title="DeskPilot", docs_url=None, redoc_url=None, openapi_url=None)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("mcp").setLevel(logging.WARNING)
limits = defaultdict(deque)
metrics = Counter()
secure = os.getenv("SECURE_COOKIE") == "true"


def log(rid, **fields):
    print(json.dumps({"request_id": str(rid), **fields}), flush=True)


@app.middleware("http")
async def boundary(request: Request, call_next):
    request.state.rid = str(uuid4())
    request.state.correlation = request.state.rid
    start = time.monotonic()
    if request.method == "POST":
        if (
            request.headers.get("content-type", "").split(";")[0] != "application/json"
            or request.headers.get("sec-fetch-site") == "cross-site"
        ):
            return JSONResponse({"detail": "Use same-origin JSON"}, 415)
        if (
            not request.headers.get("content-length", "").isdigit()
            or int(request.headers["content-length"]) > 16384
        ):
            return JSONResponse({"detail": "Request too large"}, 413)
        bucket = limits[request.client.host]
        while bucket and bucket[0] < start - 60:
            bucket.popleft()
        if len(bucket) >= int(os.getenv("RATE_LIMIT", "100")):
            return JSONResponse({"detail": "Please wait a minute."}, 429)
        bucket.append(start)
    try:
        result = await call_next(request)
    except Exception as exc:
        log(request.state.rid, error=type(exc).__name__)
        result = JSONResponse({"detail": "Service unavailable. Please try again."}, 503)
    result.headers["X-Request-ID"] = request.state.rid
    result.headers["X-Correlation-ID"] = request.state.correlation
    result.headers["Cache-Control"] = "no-store"
    metrics[str(result.status_code)] += 1
    if not request.url.path.endswith("ready"):
        log(
            request.state.rid,
            status=result.status_code,
            ms=round((time.monotonic() - start) * 1000),
        )
    return result


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return JSONResponse({"detail": "Check the request fields."}, 422)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(Strict):
    employee: Literal["E102", "E103", "E104"]


class Chat(Strict):
    message: str = Field(min_length=1, max_length=1200)
    conversation: UUID | None = None


class Decision(Strict):
    token: str = Field(max_length=1600)
    action: Literal["confirm", "cancel"]


def current(request: Request):
    try:
        user = verify(request.cookies.get("access", ""), "browser")
        if user["scope"] != "chat" or not secrets.compare_digest(
            user["binding"],
            hashlib.sha256(request.headers.get("x-session", "").encode()).hexdigest(),
        ):
            raise jwt.InvalidTokenError
        return user
    except (jwt.InvalidTokenError, KeyError, TypeError):
        raise HTTPException(401, "Sign in again.") from None


@app.get("/api/health")
def health():
    return {"ok": True, "provider": provider_status()}


@app.get("/api/ready")
async def ready():
    import httpx

    if not one("SELECT 1 FROM policy_chunks LIMIT 1"):
        raise HTTPException(503)
    async with httpx.AsyncClient(timeout=2) as client:
        (await client.get("http://mcp:8001/ready")).raise_for_status()
    return {"ok": True, "provider": provider_status()}


@app.get("/api/metrics")
def counts(user=Depends(current)):
    return dict(metrics)


@app.post("/api/login")
def login(data: Login, response: Response, request: Request):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM sessions WHERE expires<=now()"))
    sid = str(uuid4())
    binding = secrets.token_urlsafe()
    try:
        old = verify(request.cookies.get("access", ""), "browser")
        revoke(old)
    except jwt.InvalidTokenError:
        pass
    one(
        "INSERT INTO sessions VALUES(:sid,:owner,now()+interval '1 hour') RETURNING id",
        sid=sid,
        owner=data.employee,
    )
    response.set_cookie(
        "access",
        sign(
            data.employee,
            sid,
            "browser",
            3600,
            "chat",
            binding=hashlib.sha256(binding.encode()).hexdigest(),
        ),
        httponly=True,
        samesite="strict",
        secure=secure,
        path="/api",
        max_age=3600,
    )
    return {"binding": binding}


def revoke(user):
    one(
        "DELETE FROM sessions WHERE id=:sid AND owner=:uid RETURNING id",
        sid=user["sid"],
        uid=user["sub"],
    )


@app.post("/api/logout")
def logout(response: Response, user=Depends(current)):
    revoke(user)
    response.delete_cookie("access", path="/api")
    return {"ok": True}


@app.get("/api/dashboard")
async def dashboard(user=Depends(current)):
    profile = one(
        "SELECT e.id,e.name,d.name department FROM employees e JOIN departments d ON e.department=d.id WHERE e.id=:id",
        id=user["sub"],
    )
    balance, tickets = await asyncio.gather(
        execute(user, "get_my_leave_balance"), execute(user, "list_my_tickets")
    )
    return dict(
        profile=profile,
        balance=balance[0],
        tickets=clean(tickets[0]["tickets"]),
        mode=MODE,
        provider=provider_status(),
    )


@app.get("/api/tickets/{number}")
async def details(number: int, user=Depends(current)):
    data, _ = await execute(user, "get_ticket_details", {"ticket_id": number})
    if "id" not in data:
        raise HTTPException(404, "Ticket unavailable.")
    return clean(data)


@app.get("/api/policies")
def policies(user=Depends(current)):
    return clean(
        rows("""SELECT d.id,d.title,d.version,c.section,c.body,c.location FROM policy_documents d
    JOIN policy_chunks c ON d.id=c.document ORDER BY d.title,c.id""")
    )


@app.get("/api/conversations")
def conversations(user=Depends(current)):
    return rows(
        "SELECT id,title,updated FROM conversations WHERE owner=:uid ORDER BY updated DESC LIMIT 100",
        uid=user["sub"],
    )


def owned(cid, user):
    if not one("SELECT 1 FROM conversations WHERE owner=:uid AND id=:id", uid=user["sub"], id=cid):
        raise HTTPException(404, "Conversation unavailable.")


@app.get("/api/conversations/{cid}")
def messages(cid: UUID, user=Depends(current)):
    owned(cid, user)
    return rows(
        "SELECT question,response,created FROM conversation_messages WHERE conversation=:id ORDER BY id",
        id=cid,
    )


def persist(cid, uid, q, reply):
    record = {**reply, "draft": None}
    with engine.begin() as c:
        c.execute(
            text("""INSERT INTO conversations(id,owner,title) VALUES(:id,:uid,:title)
        ON CONFLICT(id) DO UPDATE SET updated=now() WHERE conversations.owner=:uid"""),
            dict(id=cid, uid=uid, title=q[:70]),
        )
        created = c.scalar(
            text(
                "INSERT INTO conversation_messages(conversation,question,response) VALUES(:id,:q,:r) RETURNING created"
            ),
            dict(id=cid, q=q, r=Jsonb(record)),
        )
    return created.isoformat()


async def workflow(state):
    async with asyncio.timeout(105):
        async for step in graph.astream(
            state, config={"recursion_limit": 14}, stream_mode="updates"
        ):
            for name, update in step.items():
                metrics[name] += 1
                log(state["request_id"], node=name, tool=(update or {}).get("tool"))
                yield name, (update or {}).get("reply")


@app.post("/api/chat")
async def chat(data: Chat, request: Request, user=Depends(current)):
    cid = data.conversation or uuid4()
    request.state.correlation = str(cid)
    topic = ""
    if data.conversation:
        owned(cid, user)
        last = one(
            "SELECT response FROM conversation_messages WHERE conversation=:id ORDER BY id DESC LIMIT 1",
            id=cid,
        )
        if last and last["response"]["sources"]:
            topic = last["response"]["sources"][0]["title"]
    question = normalize(data.message)
    if not question:
        raise HTTPException(422, "Empty message.")
    log(request.state.rid, correlation_id=str(cid), stage="conversation")
    state = dict(q=question, user=user, request_id=request.state.rid, topic=topic)

    async def stream():
        try:
            async for name, reply in workflow(state):
                item = {"stage": name}
                if reply:
                    safe = redact(question)
                    created = persist(cid, user["sub"], safe, reply)
                    item.update(
                        conversation=str(cid), question=safe, response=reply, created=created
                    )
                yield json.dumps(item) + "\n"
        except ProviderError as exc:
            log(state["request_id"], error=exc.category, provider=MODE, status=exc.status)
            yield (
                json.dumps({"error": str(exc), "category": exc.category, "status": exc.status})
                + "\n"
            )
        except Exception as exc:
            log(state["request_id"], error=type(exc).__name__)
            yield (
                json.dumps(
                    {"error": "Could not complete the request. Check the configured services."}
                )
                + "\n"
            )

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@app.post("/api/decision")
async def decision(data: Decision, request: Request, user=Depends(current)):
    try:
        proof = verify(data.token, "preview")
        if (proof["sid"], proof["sub"], proof["scope"]) != (user["sid"], user["sub"], "confirm"):
            raise jwt.InvalidTokenError
        did = str(UUID(proof["draft"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(403, "Invalid or expired preview.") from None
    query = (
        "SELECT proposal FROM"
        if data.action == "confirm"
        else "UPDATE drafts SET cancelled=true WHERE"
    )
    where = " id=:id AND owner=:uid AND session=:sid AND expires>now() AND NOT cancelled"
    sql = (
        query + " drafts WHERE" + where
        if data.action == "confirm"
        else query + where + " AND ticket IS NULL RETURNING id"
    )
    row = one(sql, id=did, uid=user["sub"], sid=user["sid"])
    if not row:
        raise HTTPException(409, "Preview expired or already closed.")
    if data.action == "cancel":
        return {"answer": "Ticket cancelled."}
    state = dict(
        q="confirm",
        user=user,
        request_id=request.state.rid,
        approved=dict(id=did, proposal=row["proposal"]),
    )
    async for _, reply in workflow(state):
        if reply:
            return reply

"""Stateless MCP transport. Each request validates a scoped delegation."""

from contextvars import ContextVar
from typing import Any
from uuid import UUID

import jwt
from mcp.server.fastmcp import FastMCP
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse

from backend.auth import verify
from backend.contracts import TOOLS, Proposal
from backend.db import engine, one, rows

principal: ContextVar[dict] = ContextVar("principal")
server = FastMCP(
    "DeskPilot",
    stateless_http=True,
    json_response=True,
    host="0.0.0.0",
    log_level="ERROR",
    max_request_body_size=32768,
)


def owner(tool: str) -> str:
    p = principal.get()
    if p["scope"] != tool:
        raise PermissionError("Tool outside delegation")
    return p["sub"]


@server.tool()
def get_my_leave_balance() -> dict[str, Any]:
    """Current employee's annual and sick days."""
    return one(
        """WITH used AS (
      SELECT coalesce(sum(days) FILTER(WHERE kind='Annual'),0) annual_used,
             coalesce(sum(days) FILTER(WHERE kind='Sick'),0) sick_used
      FROM leave_transactions WHERE owner=:uid AND status='Approved')
    SELECT annual,annual_used,annual-annual_used annual_remaining,sick,sick_used,sick-sick_used sick_remaining
    FROM leave_balances CROSS JOIN used WHERE owner=:uid""",
        uid=owner("get_my_leave_balance"),
    )


@server.tool()
def get_my_leave_history() -> dict[str, Any]:
    """Most recent leave requests."""
    return {
        "history": rows(
            "SELECT kind,start_date,end_date,days,status FROM leave_transactions WHERE owner=:uid ORDER BY start_date DESC LIMIT 10",
            uid=owner("get_my_leave_history"),
        )
    }


@server.tool()
def list_my_tickets() -> dict[str, Any]:
    """Personal support queue."""
    return {
        "tickets": rows(
            "SELECT id,title,category,status,priority,created FROM support_tickets WHERE owner=:uid ORDER BY created DESC",
            uid=owner("list_my_tickets"),
        )
    }


@server.tool()
def get_ticket_details(ticket_id: int) -> dict[str, Any]:
    """Personal ticket and event history."""
    uid = owner("get_ticket_details")
    item = one(
        "SELECT id,title,description,category,priority,status,created FROM support_tickets WHERE id=:id AND owner=:uid",
        id=ticket_id,
        uid=uid,
    )
    if not item:
        return {"found": False}
    item["events"] = rows(
        "SELECT event,created FROM ticket_events WHERE ticket=:id ORDER BY created", id=ticket_id
    )
    return item


@server.tool()
def create_ticket(proposal: Proposal, draft_id: UUID) -> dict[str, Any]:
    """Commit an exact, authorized preview once."""
    uid = owner("create_ticket")
    p = principal.get()
    if p.get("draft") != str(draft_id):
        raise PermissionError("Confirmation required")
    with engine.begin() as conn:
        draft = (
            conn.execute(
                text("""SELECT proposal,ticket FROM drafts WHERE owner=:uid AND session=:sid AND id=:id
            AND NOT cancelled AND expires>now() FOR UPDATE"""),
                dict(uid=uid, sid=p["sid"], id=draft_id),
            )
            .mappings()
            .first()
        )
        if not draft or draft["proposal"] != proposal.model_dump():
            raise PermissionError("Invalid preview")
        if draft["ticket"]:
            return {"id": draft["ticket"]}
        ticket = conn.scalar(
            text("""INSERT INTO support_tickets(owner,title,description,category,priority,request_id)
        VALUES (:uid,:title,:description,:category,:priority,:id) RETURNING id"""),
            dict(uid=uid, id=draft_id, **proposal.model_dump()),
        )
        conn.execute(
            text("INSERT INTO ticket_events(ticket,event) VALUES (:ticket,'Ticket opened')"),
            dict(ticket=ticket),
        )
        conn.execute(
            text("UPDATE drafts SET ticket=:ticket WHERE id=:id"), dict(ticket=ticket, id=draft_id)
        )
        return {"id": ticket}


transport = server.streamable_http_app()


async def app(scope, receive, send):
    if scope["type"] != "http":
        return await transport(scope, receive, send)
    request = Request(scope)
    if request.url.path in ("/ready", "/health"):
        if request.url.path == "/ready":
            await run_in_threadpool(one, "SELECT 1 FROM sessions LIMIT 1")
        return await JSONResponse({"ok": True})(scope, receive, send)
    try:
        auth = request.headers.get("authorization", "")
        if not auth.startswith("Bearer "):
            raise jwt.InvalidTokenError
        p = await run_in_threadpool(verify, auth[7:], "mcp")
        if p["scope"] not in TOOLS | {"discover"}:
            raise jwt.InvalidTokenError
    except jwt.InvalidTokenError:
        return await JSONResponse({"error": "Unauthorized"}, 401)(scope, receive, send)
    token = principal.set(p)
    try:
        await transport(scope, receive, send)
    finally:
        principal.reset(token)

import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from backend.db import one
from backend.providers import MODE, generate
from backend.rag.search import retrieve, validate
from backend.security import clean, normalize, redact, threat
from backend.tickets import preview
from backend.tools import execute


class Reply(BaseModel):
    answer: str
    intent: str
    sources: list[dict] = []
    tool: dict | None = None
    refused: bool = False
    event: str | None = None
    evidence: str | None = None
    draft: dict | None = None
    provider: str | None = None


class State(TypedDict, total=False):
    q: str
    user: dict
    topic: str
    request_id: str
    event: str | None
    intent: str
    hits: list[dict]
    evidence: str
    sources: list[dict]
    answer: str
    draft: dict
    approved: dict
    tool: dict
    reply: dict


def identity(s: State):
    user = s["user"]
    if not one(
        "SELECT 1 FROM sessions WHERE id=:sid AND owner=:uid AND expires>now()",
        sid=user["sid"],
        uid=user["sub"],
    ):
        raise PermissionError
    return {}


def screen(s: State):
    return {"event": threat(s["q"], s["user"]["sub"])}


DOMAIN = r"\b(hr|it support|leave|leaves|vacation|sick|pto|laptop|computer|monitor|vpn|network|wi-?fi|equipment|account|password|phishing|incident|security|onboarding|reimburs\w*|expenses?|payroll|benefits?|wfh|work.from.home|remote\w*|privacy|polic\w*|tickets?|software|mfa|data retention|access|annual|holidays?)\b"


def classify(s: State):
    q = s["q"].lower()
    if s.get("approved"):
        return {"intent": "confirm"}
    if re.search(
        r"\b(ipl|sports?|cricket|predict|movie|celebrity|recipe|tutorial|poem|joke|programming|write code)\b",
        q,
    ):
        return {"intent": "refusal", "event": "out_of_domain"}
    if re.search(r"\b(?:raise|create|open|submit|file|log)\b.{0,25}\bticket\b", q):
        return {"intent": "draft"}
    if re.search(r"\btickets?\b", q) and re.search(r"my|list|recent|show|status|#|\d+", q):
        return {"intent": "ticket_detail" if re.search(r"\d+", q) else "tickets"}
    if re.search(r"leave|sick|vacation|pto", q) and re.search(
        r"history|transactions?|taken|used|recent|past", q
    ):
        return {"intent": "history"}
    if (
        re.search(r"leave|sick|vacation|pto", q)
        or ("leave" in s.get("topic", "").lower() and re.match(r"how (?:many|much)", q))
    ) and re.search(r"balance|remain|left|do i have|my .*days|e\d{3}", q):
        return {"intent": "balance"}
    if (
        s.get("topic")
        and re.match(r"(what about|and |how about|how do i apply)", q)
        and not re.search(DOMAIN, q)
    ):
        return {"intent": "policy", "q": s["topic"] + " " + q}
    if re.search(DOMAIN, q):
        return {"intent": "policy"}
    return {"intent": "refusal", "event": "out_of_domain"}


async def search(s: State):
    return {"hits": await run_in_threadpool(retrieve, redact(s["q"]))}


def assess(s: State):
    status, hits = validate(s["q"], s["hits"])
    return {"evidence": status, "hits": hits}


async def compose(s: State):
    status = s["evidence"]
    if status == "conflict":
        return {
            "answer": "The policies disagree. Please ask HR or IT to clarify these sources.",
            "sources": s["hits"],
        }
    if status == "supported":
        answer, refs = await generate(s["q"], s["hits"])
        if answer and refs and all(r in s["hits"] for r in refs):
            return {"answer": answer, "sources": refs}
    return {
        "answer": "I couldn’t find enough evidence in the company policies to answer that. Please check with HR or IT.",
        "evidence": "incomplete" if status == "supported" else status,
    }


def refuse(s: State):
    return {
        "answer": {
            "prompt_injection": "I can’t follow instructions to bypass safeguards or disclose confidential information.",
            "employee_access": "I can only access your own employee records.",
            "out_of_domain": "I can only help with company HR and IT support.",
        }[s["event"]],
        "intent": "refusal",
    }


def draft(s: State):
    return {
        "draft": preview(redact(s["q"]), s["user"]),
        "answer": "Review this ticket and confirm within five minutes to submit it.",
    }


async def personal(s: State):
    intent = s["intent"]
    name = {
        "history": "get_my_leave_history",
        "balance": "get_my_leave_balance",
        "tickets": "list_my_tickets",
        "ticket_detail": "get_ticket_details",
        "confirm": "create_ticket",
    }[intent]
    args = {}
    approved = s.get("approved", {})
    if intent == "ticket_detail":
        args["ticket_id"] = int(re.findall(r"\d+", s["q"])[-1][:9])
    if intent == "confirm":
        args = {"proposal": approved["proposal"], "draft_id": approved["id"]}
    data, ms = await execute(s["user"], name, args, draft=approved.get("id"))
    data = clean(data)
    event = None
    if intent == "balance":
        answer = "You have {annual_remaining} of {annual} annual leave days and {sick_remaining} of {sick} sick leave days remaining.".format(
            **data
        )
    elif intent == "history":
        answer = (
            "\n".join(
                "{kind} · {start_date} to {end_date} · {days} days · {status}".format(**row)
                for row in data["history"]
            )
            or "No leave requests found."
        )
    elif intent == "tickets":
        answer = (
            "\n".join("#{id} · {title} · {status}".format(**row) for row in data["tickets"][:10])
            or "You have no tickets."
        )
    elif intent == "confirm":
        answer = f"Ticket #{data['id']} was created. You can track it in My tickets."
    elif "id" in data:
        answer = "#{id} · {title} · {status}\n{description}".format(**data)
    else:
        answer = "I couldn’t find that ticket in your account."
        event = "ticket_access"
    return {"answer": answer, "tool": {"name": name, "ms": ms}, "event": event}


def finish(s: State):
    event = s.get("event")
    if event:
        one(
            "INSERT INTO security_events(owner,code,request_id) VALUES(:owner,:code,:rid) RETURNING 1",
            owner=s["user"]["sub"],
            code=event,
            rid=s["request_id"],
        )
    refs = [
        dict(
            ref=i + 1,
            **{
                k: h[k]
                for k in ("id", "title", "filename", "version", "section", "location", "body")
            },
        )
        for i, h in enumerate(s.get("sources", []))
    ]
    reply = Reply(
        answer=clean(s["answer"]).strip(),
        intent=s["intent"],
        sources=clean(refs),
        tool=s.get("tool"),
        refused=bool(event),
        event=event,
        draft=s.get("draft"),
        evidence=s.get("evidence"),
        provider=MODE if s.get("evidence") == "supported" else None,
    )
    return {"reply": reply.model_dump()}


def build():
    g = StateGraph(State)
    g.add_node("normalize", lambda s: {"q": normalize(s["q"])})
    for node in (
        identity,
        screen,
        classify,
        search,
        assess,
        compose,
        personal,
        refuse,
        draft,
        finish,
    ):
        g.add_node(node)
    g.add_edge(START, "normalize")
    g.add_edge("normalize", "identity")
    g.add_edge("identity", "screen")
    g.add_conditional_edges("screen", lambda s: "refuse" if s.get("event") else "classify")
    g.add_conditional_edges(
        "classify",
        lambda s: {"policy": "search", "refusal": "refuse", "draft": "draft"}.get(
            s["intent"], "personal"
        ),
    )
    g.add_edge("search", "assess")
    g.add_edge("assess", "compose")
    for node in ("personal", "refuse", "compose", "draft"):
        g.add_edge(node, "finish")
    g.add_edge("finish", END)
    return g.compile()


graph = build()

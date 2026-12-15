"""Live database, network protocol and HTTP checks. Writes one fictional E104 ticket."""

import json
import os
import re
from uuid import uuid4

import httpx
import pytest

from backend.auth import sign
from backend.db import one
from backend.tools import execute
from scripts.run_evaluation import evaluate

pytestmark = pytest.mark.skipif(
    os.getenv("SERVICE") != "api" or os.getenv("LLM_PROVIDER") != "extractive",
    reason="Requires Compose in explicit extractive mode",
)


@pytest.fixture
def clients():
    users = []
    for uid in ("E104", "E103"):
        client = httpx.Client(base_url="http://api:8000", timeout=25)
        client.headers["X-Session"] = (
            client.post("/api/login", json={"employee": uid}).raise_for_status().json()["binding"]
        )
        users.append(client)
    yield users
    for c in users:
        c.post("/api/logout", json={})
        c.close()


def turn(client, q):
    r = client.post("/api/chat", json={"message": q}).raise_for_status()
    return json.loads(r.text.splitlines()[-1])


def test_api(clients):
    a, b = clients
    assert a.get("/api/dashboard", headers={"X-Session": b.headers["X-Session"]}).status_code == 401
    assert a.post("/api/chat", json={"message": "leave", "employee": "E103"}).status_code == 422
    assert a.post("/api/chat", json={"message": "a" * 17000}).status_code == 413
    assert a.post("/api/chat", json={"message": ""}).status_code == 422
    msg = turn(a, "What is the annual leave policy? Email alex@example.org")
    cid = msg["conversation"]
    assert "alex@example.org" not in a.get("/api/conversations/" + cid).text
    assert b.get("/api/conversations/" + cid).status_code == 404
    assert b.post("/api/chat", json={"message": "my leave", "conversation": cid}).status_code == 404
    cookie = a.cookies.get("access")
    a.post("/api/logout", json={}).raise_for_status()
    assert a.get("/api/dashboard", headers={"cookie": "access=" + cookie}).status_code == 401


def test_tickets(clients):
    a, b = clients

    def tickets():
        return a.get("/api/dashboard").raise_for_status().json()["tickets"]

    def draft():
        return turn(a, "My laptop is not connecting to Wi-Fi. Please raise an IT ticket.")[
            "response"
        ]["draft"]

    def decide(c, d, action="confirm"):
        return c.post("/api/decision", json={"action": action, "token": d["token"]})

    before = len(tickets())
    first = draft()
    assert first["category"] == "IT"
    assert decide(a, first, "cancel").status_code == 200
    assert decide(a, first).status_code == 409
    second = draft()
    assert decide(b, second).status_code == 403
    assert decide(a, {"token": "invalid"}).status_code == 403
    assert len(tickets()) == before
    confirmed = decide(a, second).raise_for_status().json()
    assert confirmed["tool"]["name"] == "create_ticket"
    assert decide(a, second).json()["answer"] == confirmed["answer"]
    number = re.search(r"#(\d+)", confirmed["answer"])[1]
    after = tickets()
    assert len(after) == before + 1 and str(after[0]["id"]) == number
    url = "/api/tickets/" + number
    assert a.get(url).json()["events"][0]["event"] == "Ticket opened"
    assert b.get(url).status_code == 404
    assert turn(b, "Show ticket #" + number)["response"]["refused"]
    assert a.get("/api/tickets/1048").status_code == 404


@pytest.mark.asyncio
async def test_mcp_authority():
    sid = str(
        one(
            "INSERT INTO sessions VALUES(gen_random_uuid(),'E102',now()+interval '1 minute') RETURNING id"
        )["id"]
    )
    try:
        user = dict(sub="E102", sid=sid)
        # Unknown input cannot change identity, even if ignored by the SDK.
        try:
            result, _ = await execute(user, "get_my_leave_balance", {"employee_id": "E103"})
        except ExceptionGroup:
            pass
        else:
            assert result["annual_remaining"] == 12
        with pytest.raises(ExceptionGroup):
            await execute(
                user,
                "create_ticket",
                {
                    "draft_id": str(uuid4()),
                    "proposal": {
                        "title": "Test",
                        "description": "Test",
                        "category": "IT",
                        "priority": "High",
                    },
                },
            )
        async with httpx.AsyncClient() as client:
            for token in (
                "fake",
                sign("E103", sid, "mcp", 10, "discover"),
                sign("E102", sid, "mcp", -5, "discover"),
                sign("E102", sid, "browser", 10, "chat"),
            ):
                assert (
                    await client.post(
                        "http://mcp:8001/mcp", headers={"Authorization": "Bearer " + token}, json={}
                    )
                ).status_code == 401
    finally:
        one("DELETE FROM sessions WHERE id=:sid RETURNING id", sid=sid)


def test_evaluation(monkeypatch):
    monkeypatch.setenv("API_URL", "http://api:8000")
    report = evaluate()
    assert all(r["passed"] for r in report["results"]), [
        r for r in report["results"] if not r["passed"]
    ]


def test_no_direct_employee_sql():
    from sqlalchemy.exc import ProgrammingError

    with pytest.raises(ProgrammingError):
        one("SELECT * FROM leave_balances")


def test_context_and_access(clients):
    a, b = clients
    first = turn(a, "How many days of annual leave do I get per year?")
    assert "20 working days" in first["response"]["answer"]
    second = a.post(
        "/api/chat",
        json={"message": "What about carryover?", "conversation": first["conversation"]},
    )
    answer = json.loads(second.text.splitlines()[-1])["response"]
    assert answer["sources"][0]["section"] == "Carryover and expiry"
    assert a.get("/api/dashboard").json()["balance"]["annual_remaining"] == 18
    assert b.get("/api/dashboard").json()["balance"]["sick_remaining"] == 9


def test_submission_scenarios():
    from scripts.test_gemini import verify_application

    with httpx.Client(base_url="http://api:8000", timeout=25) as client:
        verify_application(client, "extractive")

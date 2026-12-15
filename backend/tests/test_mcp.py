import os

import pytest

from backend.contracts import TOOLS
from backend.db import one
from backend.tools import execute

pytestmark = pytest.mark.skipif(
    os.getenv("SERVICE") != "api", reason="Requires Compose API role and MCP"
)


@pytest.fixture
def user():
    sid = one(
        "INSERT INTO sessions VALUES(gen_random_uuid(),'E102',now()+interval '5 minutes') RETURNING id"
    )["id"]
    yield {"sub": "E102", "sid": str(sid)}
    one("DELETE FROM sessions WHERE id=:sid RETURNING id", sid=sid)


@pytest.mark.asyncio
async def test_protocol(user):
    assert set((await execute(user, "discover"))[0]["tools"]) == TOOLS
    assert (await execute(user, "get_my_leave_balance"))[0]["annual_remaining"] == 12
    assert len((await execute(user, "get_my_leave_history"))[0]["history"]) == 3
    assert (await execute(user, "get_ticket_details", {"ticket_id": 1041}))[0] == {"found": False}

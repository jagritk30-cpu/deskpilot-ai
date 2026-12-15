from time import time
from uuid import UUID, uuid4

import jwt

from backend.db import keys, one


def sign(owner: str, sid: str, audience: str, ttl: int, scope: str, **extra) -> str:
    now = int(time())
    return jwt.encode(
        dict(
            iss="deskpilot",
            sub=owner,
            sid=sid,
            aud=audience,
            iat=now,
            exp=now + ttl,
            jti=str(uuid4()),
            scope=scope,
            **extra,
        ),
        keys["delegation" if audience == "mcp" else "signing"],
        algorithm="HS256",
    )


def verify(token: str, audience: str) -> dict:
    data = jwt.decode(
        token,
        keys["delegation" if audience == "mcp" else "signing"],
        algorithms=["HS256"],
        issuer="deskpilot",
        audience=audience,
        options={"strict_aud": True, "require": "iss sub sid aud iat exp jti scope".split()},
    )
    try:
        UUID(str(data["sid"]))
        UUID(str(data["jti"]))
        if not isinstance(data["scope"], str) or not data["scope"]:
            raise ValueError
    except ValueError as exc:
        raise jwt.InvalidTokenError from exc
    if not one(
        "SELECT 1 FROM sessions WHERE id=:sid AND owner=:owner AND expires>now()",
        sid=data["sid"],
        owner=data["sub"],
    ):
        raise jwt.InvalidTokenError
    return data

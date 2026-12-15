import json
import os
from pathlib import Path

from sqlalchemy import URL, create_engine, text

service = os.getenv("SERVICE", "postgres")
keys = json.loads(Path(f"/{service}_keys/config").read_text()) if service != "postgres" else {}
engine = create_engine(
    URL.create(
        "postgresql+psycopg",
        username=service,
        password=keys.get("password", os.getenv("POSTGRES_PASSWORD")),
        host="db",
        database="deskpilot",
    ),
    pool_pre_ping=True,
    pool_timeout=5,
    connect_args={"connect_timeout": 4, "options": "-c statement_timeout=6000"},
)


def rows(sql: str, **params) -> list[dict]:
    with engine.begin() as c:
        return [dict(r) for r in c.execute(text(sql), params).mappings()]


def one(sql: str, **params) -> dict | None:
    return next(iter(rows(sql, **params)), None)

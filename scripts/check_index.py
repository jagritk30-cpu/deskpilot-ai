"""Run under the migration role in Compose. Roll back test-only index mutations."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from sqlalchemy import text

from backend.db import engine
from backend.rag import index


def check():
    with engine.connect() as conn, TemporaryDirectory() as name:

        @contextmanager
        def transaction():
            yield conn

        with patch.object(index.engine, "begin", transaction):
            assert index.ingest() == dict(updated=0, removed=0)
            root = Path(name)
            sample = next(Path("data/policies").glob("*.md"))
            destination = root / sample.name
            destination.write_text(sample.read_text() + "\n## Bonus\nExample extra passage.")
            assert index.ingest(root) == dict(updated=1, removed=9)
            assert conn.scalar(text("SELECT count(*) FROM policy_chunks")) == 3
            destination.write_text(sample.read_text())
            assert index.ingest(root)["updated"] == 1
            assert conn.scalar(text("SELECT count(*) FROM policy_chunks")) == 2
            conn.rollback()
    print("Incremental ingestion and rollback checks passed")


if __name__ == "__main__":
    check()

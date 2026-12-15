import hashlib
import math
import re
from collections import Counter
from pathlib import Path

import httpx
from pydantic import Field
from pydantic_settings import BaseSettings
from sqlalchemy import text

from backend.db import engine
from backend.security import INJECTION, normalize, redact


class SearchSettings(BaseSettings):
    embed_model: str = "local-v1"
    ollama_url: str = "http://host.docker.internal:11434"
    dimensions: int = Field(768, ge=64, le=4096)
    chunk_size: int = Field(110, ge=20, le=500)
    overlap: int = Field(18, ge=0)
    top_k: int = Field(5, ge=1, le=15)
    threshold: float = Field(0.12, ge=0, le=1)
    rerank: bool = True


cfg = SearchSettings()
STOP = set(
    "a an of is am me i my what how do does we are to the on for at by from when which in it and can will take as many there about you could please show tell get need company our this employee employees policy policies days process requesting request explain your us rules guidelines per year allowed available apply much receive should if want possible".split()
)
ALIASES = {
    "leaves": "leave",
    "vacation": "annual",
    "holiday": "annual",
    "illness": "sick",
    "notebook": "laptop",
    "computer": "laptop",
    "remote": "home",
    "wfh": "home",
    "forgotten": "reset",
    "forgot": "reset",
    "expenses": "expense",
    "reimburse": "reimbursement",
    "reimbursed": "reimbursement",
    "joining": "onboarding",
    "wifi": "network",
    "personal": "privacy",
    "breach": "incident",
    "equipment": "laptop",
    "allowance": "entitlement",
    "working": "work",
    "remotely": "home",
    "pto": "annual",
}


def terms(q: str) -> list[str]:
    return [ALIASES.get(w, w) for w in re.findall("[a-z0-9]+", q.lower()) if w not in STOP]


def embed(value: str) -> list[float]:
    """Local signed feature hashing over concepts, bigrams and subwords, or Ollama."""
    if cfg.embed_model != "local-v1":
        response = httpx.post(
            cfg.ollama_url + "/api/embed",
            json={"model": cfg.embed_model, "input": value},
            timeout=30,
        )
        response.raise_for_status()
        vector = response.json()["embeddings"][0]
        if len(vector) != cfg.dimensions:
            raise ValueError("Set DIMENSIONS to match the embedding model")
        return vector
    words = terms(value)
    vector = [0.0] * cfg.dimensions
    features = Counter(words)
    for a, b in zip(words, words[1:]):
        features[a + " " + b] += 0.6
    for word in words:
        for i in range(len(word) - 3):
            features["~" + word[i : i + 4]] += 0.16
    for feature, weight in features.items():
        h = int.from_bytes(hashlib.blake2b(feature.encode(), digest_size=8).digest(), "big")
        vector[(h >> 1) % len(vector)] += math.copysign(
            math.sqrt(weight) if weight >= 1 else weight, 1 if h & 1 else -1
        )
    norm = math.hypot(*vector) or 1
    return [x / norm for x in vector]


def chunks(source: str, size: int, overlap: int):
    if not 0 <= overlap < size:
        raise ValueError("Overlap must be smaller than chunk size")
    lines = source.splitlines()
    for n, line in enumerate(lines):
        if not line.startswith("## "):
            continue
        end = next((i for i in range(n + 1, len(lines)) if lines[i].startswith("#")), len(lines))
        body = normalize(" ".join(lines[n + 1 : end]))
        section = normalize(line[3:])
        if INJECTION.search(section + " " + body) or redact(body) != body:
            continue
        words = body.split()
        for start in range(0, len(words), size - overlap):
            yield section, f"L{n + 1}–{end}", " ".join(words[start : start + size])
            if start + size >= len(words):
                break


def ingest(root=Path("data/policies")):
    files = sorted(root.glob("*.md"))
    if not files:
        raise ValueError("Refusing to sync an empty policy directory")
    model = f"{cfg.embed_model}:{cfg.dimensions}"
    updated = 0
    with engine.begin() as c:
        c.execute(text("SELECT pg_advisory_xact_lock(71852)"))
        for path in files:
            raw = path.read_text()
            title = normalize(raw.splitlines()[0].removeprefix("# "))
            version = re.search(r"Version ([0-9.]+)", raw)[1]
            digest = hashlib.sha256(
                f"3|{raw}|{model}|{cfg.chunk_size}|{cfg.overlap}".encode()
            ).hexdigest()
            if (
                c.scalar(text("SELECT hash FROM policy_documents WHERE id=:id"), {"id": path.stem})
                == digest
            ):
                continue
            if INJECTION.search(title) or redact(title) != title:
                raise ValueError("Unsafe title")
            c.execute(text("DELETE FROM policy_documents WHERE id=:id"), dict(id=path.stem))
            c.execute(
                text("INSERT INTO policy_documents VALUES(:id,:file,:title,:version,:model,:hash)"),
                dict(
                    id=path.stem,
                    file=path.name,
                    title=title,
                    version=version,
                    model=model,
                    hash=digest,
                ),
            )
            for i, (section, loc, body) in enumerate(chunks(raw, cfg.chunk_size, cfg.overlap)):
                vector = embed(f"{title} {section} {section} {body}")
                c.execute(
                    text(
                        "INSERT INTO policy_chunks(id,document,section,location,body,embedding) VALUES(:id,:doc,:section,:loc,:body,CAST(:vector AS vector))"
                    ),
                    dict(
                        id=f"{path.stem}-{i}",
                        doc=path.stem,
                        section=section,
                        loc=loc,
                        body=body,
                        vector=str(vector),
                    ),
                )
            updated += 1
        removed = c.execute(
            text("DELETE FROM policy_documents WHERE NOT(id=ANY(:ids))"),
            dict(ids=[p.stem for p in files]),
        ).rowcount
    return dict(updated=updated, removed=removed)

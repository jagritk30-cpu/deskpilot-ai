"""Isolated live provider probe, leaves the main API and its index unchanged."""

import asyncio
import json
import os

from backend.providers import Ollama, generate
from backend.rag.index import cfg, embed
from backend.rag.search import retrieve, validate
from scripts.run_evaluation import CASES


async def check():
    results = []
    for query, _, fragment in CASES[:5]:
        status, refs = validate(query, retrieve(query))
        assert status == "supported"
        answer, sources = await generate(query, refs, Ollama())
        results.append(
            dict(
                query=query,
                answer=answer,
                sources=[r["id"] for r in sources],
                passed=bool(fragment in answer and sources),
            )
        )
    cfg.embed_model = "all-minilm"
    cfg.dimensions = 384
    a, b, c = map(embed, ["annual leave", "annual leave entitlement", "reset my password"])
    similar = sum(x * y for x, y in zip(a, b))
    unrelated = sum(x * y for x, y in zip(a, c))
    print(
        json.dumps(
            dict(
                model=os.environ["OLLAMA_MODEL"],
                embedding=cfg.embed_model,
                related=similar,
                unrelated=unrelated,
                results=results,
            ),
            indent=2,
        )
    )
    assert similar > unrelated
    assert all(r["passed"] for r in results)


if __name__ == "__main__":
    asyncio.run(check())

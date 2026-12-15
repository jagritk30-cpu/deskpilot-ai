"""Models compose extractive answers by selecting ordered source sentences."""

import json
import os
import re
from typing import Protocol

import httpx

from backend.gemini import INSTRUCTIONS, GeminiProvider, Selection
from backend.security import redact


class Selector(Protocol):
    async def select(self, question: str, passages: list[str]) -> Selection: ...


class Ollama:
    async def select(self, question: str, passages: list[str]) -> Selection:
        # Constrain the decoder to references in this retrieval result.
        schema = Selection.model_json_schema()
        schema["properties"]["sentences"].update(
            items={"type": "integer", "enum": list(range(len(passages)))}, maxItems=4
        )
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                os.environ["OLLAMA_URL"] + "/api/chat",
                json={
                    "model": os.environ["OLLAMA_MODEL"],
                    "stream": False,
                    "format": schema,
                    "options": {"temperature": 0, "seed": 42, "num_predict": 48, "num_ctx": 2048},
                    "messages": [
                        {"role": "system", "content": INSTRUCTIONS},
                        {
                            "role": "user",
                            "content": json.dumps(
                                {"question": question, "sentences": dict(enumerate(passages))}
                            ),
                        },
                    ],
                },
            )
            response.raise_for_status()
            return Selection.model_validate_json(response.json()["message"]["content"])


class OpenAISelector:
    async def select(self, question: str, passages: list[str]) -> Selection:
        from openai import AsyncOpenAI

        async with AsyncOpenAI(timeout=20, max_retries=0) as client:
            result = await client.responses.parse(
                model=os.environ["OPENAI_MODEL"],
                store=False,
                instructions=INSTRUCTIONS,
                input=json.dumps({"question": question, "sentences": dict(enumerate(passages))}),
                text_format=Selection,
            )
            return Selection.model_validate(result.output_parsed)


def provider_for(mode: str) -> Selector | None:
    if mode == "extractive":
        return None
    available = {"gemini": GeminiProvider, "ollama": Ollama, "openai": OpenAISelector}
    if mode not in available:
        raise ValueError("Unsupported LLM_PROVIDER")
    return available[mode]()


MODE = os.getenv("LLM_PROVIDER", os.getenv("PROVIDER", "gemini")).strip().lower()
selector = provider_for(MODE)


def provider_status() -> dict:
    if isinstance(selector, GeminiProvider):
        return {
            "name": MODE,
            "model": selector.settings.model,
            "configured": selector.settings.configured,
        }
    return {"name": MODE, "configured": MODE != "openai" or bool(os.getenv("OPENAI_API_KEY"))}


async def generate(
    query: str, evidence: list[dict], model: Selector | None = selector
) -> tuple[str, list[dict]]:
    sentences = [
        (i, s) for i, h in enumerate(evidence) for s in re.split(r"(?<=[.!?])\s+", h["body"])
    ]
    if model:
        choice = await model.select(redact(query), [s for _, s in sentences])
        indexes = list(dict.fromkeys(choice.sentences))[:4]
    else:
        indexes = [j for j, (i, _) in enumerate(sentences) if i == 0]
    if not indexes or any(j < 0 or j >= len(sentences) for j in indexes):
        return "", []
    # A selected procedure can depend on the lead sentence of its section.
    # Preserve that context before truncating to the four-sentence budget.
    if model:
        ordered = []
        for j in indexes:
            source = sentences[j][0]
            lead = next(k for k, (i, _) in enumerate(sentences) if i == source)
            ordered.extend((lead, j))
        indexes = list(dict.fromkeys(ordered))[:4]
    refs = []
    parts = []
    for j in indexes:
        i, s = sentences[j]
        if i not in refs:
            refs.append(i)
        parts.append(s)
    return " ".join(parts), [evidence[i] for i in refs]

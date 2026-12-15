from backend.db import rows
from backend.rag.index import cfg, embed, terms
from backend.security import INJECTION, normalize, redact


def retrieve(query: str, document: str | None = None) -> list[dict]:
    words = set(terms(query))
    if not words:
        return []
    hits = rows(
        """SELECT c.id,d.title,d.filename,d.version,c.section,c.location,c.body,
    1-(embedding <=> CAST(:vector AS vector)) AS similarity,
    ts_rank_cd(search,to_tsquery('english',:words)) AS lexical
    FROM policy_chunks c JOIN policy_documents d ON c.document=d.id
    WHERE d.model=:model AND (:doc='' OR d.id=:doc)
    ORDER BY (1-(embedding <=> CAST(:vector AS vector)))+least(ts_rank_cd(search,to_tsquery('english',:words)),0.2) DESC,c.id LIMIT :k""",
        vector=str(embed(query)),
        words=" | ".join(sorted(words)),
        doc=document or "",
        model=f"{cfg.embed_model}:{cfg.dimensions}",
        k=cfg.top_k,
    )
    for hit in hits:
        title = set(terms(hit["title"]))
        heading = set(terms(hit["section"]))
        tokens = set(terms(hit["body"])) | heading | title
        hit["coverage"] = len(words & tokens) / len(words)
        hit["score"] = hit["similarity"] + min(hit.pop("lexical"), 0.2)
        if cfg.rerank:
            hit["score"] += (
                0.35 * hit["coverage"] + 0.15 * len(words & heading) + 0.12 * len(words & title)
            )
    return sorted(hits, key=lambda h: -h["score"])


def validate(query: str, hits: list[dict]) -> tuple[str, list[dict]]:
    safe = []
    for hit in hits:
        content = normalize(" ".join(hit[key] for key in ("title", "section", "body")))
        if (
            INJECTION.search(content)
            or redact(content) != content
            or not hit.get("similarity", hit["score"]) >= cfg.threshold
        ):
            continue
        if hit["coverage"] > 0:
            safe.append(hit)
    if not safe:
        return "missing", []
    best = safe[0]
    if best["coverage"] < 0.65:
        return "incomplete", []
    candidates = [h for h in safe if h["coverage"] >= 0.65 and h["score"] >= 0.8 * best["score"]]
    for hit in safe[1:]:
        if (
            hit["section"].casefold() == best["section"].casefold()
            and hit["body"] != best["body"]
            and hit["filename"] != best["filename"]
        ):
            return "conflict", [best, hit]
    # Avoid answering a narrower question from a general entitlement alone.
    specific = (
        set(terms(query))
        - set(terms(best["title"]))
        - set("paid allowed per year available submit apply entitlement much days".split())
    )
    present = set(terms(best["section"] + " " + best["body"]))
    if specific - present:
        return "incomplete", []
    return "supported", candidates

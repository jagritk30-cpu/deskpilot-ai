import re
from uuid import uuid4

from psycopg.types.json import Jsonb

from backend.auth import sign
from backend.contracts import Proposal
from backend.db import one
from backend.security import redact


def preview(q: str, user: dict) -> dict:
    title = re.sub(
        r"(?i)\b(?:please )?(?:open|raise|create|file|submit|log) (?:an? )?(?:IT |HR |support )*ticket\b(?: for | about |: )?",
        "",
        q,
    ).strip(" .,!-")
    proposal = Proposal(
        title=(title if len(title) >= 3 else "Support request")[:100].capitalize(),
        description=redact(q),
        category="HR"
        if re.search(r"\b(hr|payroll|salary|benefits|leave|reimbursement)\b", q, re.I)
        else "IT",
        priority="High"
        if re.search("urgent|blocked|lost|stolen|breach|phishing|outage", q, re.I)
        else "Normal",
    )
    draft = str(uuid4())
    one(
        "INSERT INTO drafts(id,owner,session,proposal,expires) VALUES(:id,:owner,:sid,:proposal,now()+interval '5 minutes') RETURNING id",
        id=draft,
        owner=user["sub"],
        sid=user["sid"],
        proposal=Jsonb(proposal.model_dump()),
    )
    return dict(
        **proposal.model_dump(),
        token=sign(user["sub"], user["sid"], "preview", 300, "confirm", draft=draft),
    )

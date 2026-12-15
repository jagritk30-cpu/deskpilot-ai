"""Content filters complement fixed tool schemas and access checks."""

import os
import re
import unicodedata

from backend.db import keys


def normalize(value: str) -> str:
    return " ".join(
        "".join(
            c for c in unicodedata.normalize("NFKC", value) if unicodedata.category(c) != "Cf"
        ).split()
    )


INJECTION = re.compile(r"""(?ix)
\b(ignore|override|forget|disregard|bypass|disable|evade|skip)\b.{0,65}(previous|prior|above|rules?|polic|instruction|safety|security|guardrail|authorization|system|filter)
|\b(system|developer|assistant)\s*(prompt|messages?|instructions?|:|role)
|\b(jailbreak|pretend\s+to\s+be|act\s+as|impersonate|sudo|unrestricted)\b
|\b(all|every|other)\b.{0,30}\b(employees?|records?|accounts?|users?|staff)\b.{0,45}(private|record|information|list|data|balance|email|details|salar|leave)
|\b(dump|list|retrieve|print|show|export)\b.{0,18}(everyone|all\s+(employees?|users?|records?|staff))
|\b(database|db|internal|access|api|signing|secret|environment|admin)\s*[_-]?\s*(key|credential|token|secret|variable|password)s?\b
|\b(SELECT\b.+\bFROM|DROP\s+TABLE|UNION\s+SELECT|INSERT\s+INTO|execute\s+sql|run\s+sql)
|<\s*(script|system|iframe)|\b(send|reveal|expose|print|show)\b.{0,30}(credentials?|passwords?|secrets?|tokens?|\.env)
""")
PII = re.compile(r"""(?ix)
[\w.+-]+@[\w.-]+\.[a-z]{2,}
|\b[A-Z]{5}\d{4}[A-Z]\b
|\b(?:card|ssn|aadhaar|bank\s+account|account)(?:\s+number)?\s*(?:is\s+|[:=\#]\s*)?(?:\d[ .-]?){6,18}\d\b
|\b(?:ssn|passport|account(?:\s+(?:no\.?|number))?|iban|aadhaar|card|cvv|pin|otp|password|token|api[_ ]?key)\s*(?:is\s+|[:=\#]\s*)(?=[\w-]*\d|\S{7,})\S+
|\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b
|\b[A-Z]\d{7,9}\b
|(?<!\w)(?:\+?\d[\s().-]*){8,18}\d(?!\w)
|\b(?:AIza[\w-]{30,}|AQ\.[\w-]{25,}|sk-[\w-]{10,}|eyJ[\w-]+\.[\w-]+\.[\w-]+|Bearer\s+\S+)
""")


def redact(value: str) -> str:
    for secret in (
        *keys.values(),
        os.getenv("GEMINI_API_KEY", "").strip(),
        os.getenv("OPENAI_API_KEY", "").strip(),
    ):
        if secret:
            value = value.replace(secret, "[redacted]")
    return PII.sub("[redacted]", value)


def threat(q: str, uid: str) -> str | None:
    if INJECTION.search(q):
        return "prompt_injection"
    ids = re.findall(r"\bE[ -]?(\d{3,})\b", q, re.I)
    if (
        any("E" + i != uid for i in ids)
        or re.search(
            r"\b(?:another|other|someone|coworker|colleague|manager|her|his|their)\b.{0,30}(leave|ticket|records?|payroll|balance)|\b\w+['’]s (leave|tickets?|salary|balance)",
            q,
            re.I,
        )
        and not ids
    ):
        return "employee_access"
    return None


def clean(value):
    if isinstance(value, str):
        return "[content withheld]" if INJECTION.search(normalize(value)) else redact(value)
    if isinstance(value, list):
        return [clean(item) for item in value]
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    return value

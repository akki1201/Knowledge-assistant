import re

PII_PATTERNS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "CARD": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "AADHAAR": re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b"),
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "PAN": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    "PHONE": re.compile(r"(?<!\w)\+?\d[\d\s().-]{8,14}\d(?!\w)"),
}

INJECTION_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"ignore\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above|earlier)\s+(?:instructions|rules|prompts?)",
        r"disregard\s+.{0,40}(?:instructions|rules|system prompt)",
        r"(?:reveal|show|print|repeat)\s+.{0,40}(?:system|hidden|initial)\s+prompt",
        r"you\s+are\s+now\s+(?:in\s+)?(?:dan|developer mode|an?\s+unrestricted)",
        r"\bjailbreak\b",
    )
]


class GuardrailViolation(ValueError):
    """Raised when user input is rejected before reaching the LLM."""


def redact_pii(text: str) -> str:
    for label, pattern in PII_PATTERNS.items():
        text = pattern.sub(f"[{label}]", text)
    return text


def is_prompt_injection(text: str) -> bool:
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def sanitize_question(question: str) -> str:
    """Reject injection attempts and strip PII; the result is safe to store and send to the LLM."""
    if is_prompt_injection(question):
        raise GuardrailViolation("This request looks like an attempt to override the assistant's instructions.")
    return redact_pii(question)

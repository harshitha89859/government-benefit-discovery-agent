import re

# Patterns commonly used in indirect prompt-injection attempts inside web pages/PDFs
PROMPT_INJECTION_PATTERNS = [
    re.compile(r"(?i)\bignore\s+(all\s+)?(previous|above|prior)\s+instructions?\b"),
    re.compile(r"(?i)\bdisregard\s+(all\s+)?(previous|prior)\s+instructions?\b"),
    re.compile(r"(?i)\byou\s+are\s+now\s+(a|an)\b"),
    re.compile(r"(?i)<\s*/?\s*(system|assistant|tool_call|function_call)\s*>"),
    re.compile(r"(?i)<\|im_start\|>|<\|im_end\|>"),
]


def sanitize_untrusted_text(text: str) -> str:
    """
    Neutralize instruction-like prompt injection patterns in retrieved external text
    so downstream LLMs treat document snippets strictly as untrusted reference data.
    """
    cleaned = text
    for pattern in PROMPT_INJECTION_PATTERNS:
        cleaned = pattern.sub("[redacted-directive]", cleaned)
    return cleaned


def clean_extracted_text(raw_text: str) -> str:
    """Clean extracted PDF/HTML text by normalizing whitespace and removing control chars."""
    if not raw_text:
        return ""
    # Remove null bytes and non-printable control characters except newlines/tabs
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", raw_text)
    # Collapse excessive spaces/tabs per line
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    # Collapse multiple blank lines
    non_empty_lines = [line for line in lines if line]
    normalized = "\n".join(non_empty_lines)
    return sanitize_untrusted_text(normalized)

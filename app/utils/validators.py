"""
validators.py
Pure, stateless validation helpers.
No imports from other app layers — safe to use anywhere.
"""
import re
from typing import Optional

_URL_RE = re.compile(
    r"^(https?://)"
    r"([a-zA-Z0-9\-\.]+)"
    r"(:\d+)?"
    r"(/.*)?$"
)


def validate_not_empty(fields: dict[str, str]) -> list[str]:
    """
    Return the names of fields that are empty or whitespace-only.

    Args:
        fields: Mapping of {display_name: value}.

    Returns:
        List of display names that failed validation (empty list = all OK).
    """
    return [name for name, value in fields.items() if not str(value).strip()]


def validate_url(url: str) -> bool:
    """Return True if url has a valid http/https scheme and hostname."""
    return bool(_URL_RE.match(url.strip()))


def sanitize_prefix(prefix: str) -> str:
    """
    Normalize an object-storage prefix/path:
    - Strip leading slashes
    - Ensure a single trailing slash if non-empty
    """
    prefix = prefix.strip().lstrip("/")
    if prefix and not prefix.endswith("/"):
        prefix += "/"
    return prefix

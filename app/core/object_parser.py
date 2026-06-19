"""
object_parser.py
Pure functions to parse mc.exe ls output into structured dicts.
No UI, no subprocess, no state — fully unit-testable in isolation.
"""
import re
from typing import Optional

_LS_LINE_RE = re.compile(
    r"^\[(.+?)\]\s+([\d.]+\s*\S*)\s+(.+)$"
)

_SIZE_RE = re.compile(r"^([\d.]+)\s*(\S+)$")

# S3 / MinIO storage-class tokens that may appear between size and name.
_STORAGE_CLASSES = frozenset({
    "STANDARD",
    "REDUCED_REDUNDANCY",
    "STANDARD_IA",
    "ONEZONE_IA",
    "INTELLIGENT_TIERING",
    "GLACIER",
    "DEEP_ARCHIVE",
    "GLACIER_IR",
    "EXPRESS_ONEZONE",
})


def _strip_storage_class(rest: str) -> str:
    """Remove the optional storage-class token from the tail of an ls line."""
    first, _, _ = rest.partition(" ")
    if first in _STORAGE_CLASSES:
        return rest[len(first) + 1:]
    return rest


def parse_ls_line(line: str) -> Optional[dict]:
    """
    Parse a single line from ``mc ls`` output for object listing.

    Two possible formats (storage class is optional)::

        [2025-06-19 10:30:00 UTC]  1.2MiB filename.pdf
        [2025-06-19 10:30:00 UTC]  0B  folder/
        [2025-06-19 10:30:00 UTC]  327KiB STANDARD jigokuraku-s2.jpg
        [2025-06-19 10:30:00 UTC]  0B STANDARD /

    Returns a dict with keys *name*, *entry*, *size*, *size_bytes*,
    *date* and *is_dir*, or ``None`` if the line doesn't match.
    """
    line = line.strip()
    if not line:
        return None

    match = _LS_LINE_RE.match(line)
    if not match:
        return None

    date = match.group(1).strip()
    size_raw = match.group(2).strip()
    raw_name = _strip_storage_class(match.group(3).strip())

    if not raw_name or raw_name == "/":
        return None

    is_dir = raw_name.endswith("/")
    name = raw_name.rstrip("/")

    if not name:
        return None

    entry = name.split("/")[-1] if "/" in name else name

    return {
        "name": name,
        "entry": entry,
        "size": size_raw,
        "size_bytes": _parse_size_to_bytes(size_raw),
        "date": date,
        "is_dir": is_dir,
    }


def _parse_size_to_bytes(size_str: str) -> int:
    match = _SIZE_RE.match(size_str)
    if not match:
        return 0
    value = float(match.group(1))
    unit = match.group(2).lower()
    units = {"b": 1, "kib": 1024, "mib": 1024 ** 2, "gib": 1024 ** 3, "tib": 1024 ** 4}
    return int(value * units.get(unit, 1))


def parse_bucket_line(line: str) -> Optional[str]:
    """
    Extract a bucket name from an ``mc ls [alias]`` line.

    Expected format::

        https://play.min.io/bucket-name/

    Returns the bucket name or ``None``.
    """
    line = line.strip()
    if not line:
        return None
    for part in line.split():
        if part.endswith("/"):
            name = part.rstrip("/")
            if "/" in name:
                name = name.rsplit("/", 1)[-1]
            return name
    return None

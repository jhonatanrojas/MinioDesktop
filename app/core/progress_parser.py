"""
progress_parser.py
Pure functions to parse mc.exe output lines for progress information.
No state, no side effects — fully unit-testable in isolation.
"""
import re
from typing import Optional

_PERCENT_RE = re.compile(r"(\d+\.?\d*)\s*%")
_SIZE_RE = re.compile(
    r"([\d.]+)\s*(B|KiB|MiB|GiB|TiB)\s*/\s*([\d.]+)\s*(B|KiB|MiB|GiB|TiB)"
)


def parse_progress(line: str) -> Optional[float]:
    """
    Extract a progress percentage from an mc output line.

    mc cp / mc mirror print lines like:
        5.23 MiB / 10.00 MiB ▓▓▓░░░ 52.30% 1.2 MiB/s

    Returns a float in [0.0, 1.0] or None if not found.
    """
    match = _PERCENT_RE.search(line)
    if match:
        return min(float(match.group(1)) / 100.0, 1.0)
    return None


def parse_transfer_info(line: str) -> Optional[dict]:
    """
    Extract transferred / total size from an mc output line.

    Returns:
        {"transferred": float, "transferred_unit": str,
         "total": float, "total_unit": str}
        or None if not found.
    """
    match = _SIZE_RE.search(line)
    if match:
        return {
            "transferred": float(match.group(1)),
            "transferred_unit": match.group(2),
            "total": float(match.group(3)),
            "total_unit": match.group(4),
        }
    return None

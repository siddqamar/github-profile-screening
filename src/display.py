"""Display helpers for table/CSV output."""

from __future__ import annotations

from typing import Any


def display_value(value: Any, default: str = "N/A") -> Any:
    """Return value if meaningful, otherwise a placeholder like N/A."""
    if value is None:
        return default
    if isinstance(value, str) and not value.strip():
        return default
    if isinstance(value, (list, tuple, set, dict)) and not value:
        return default
    return value

"""Pure helpers shared by the Sinum bridge."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


def clamp_heat_pump_target(
    value: Any, minimum: Any = 0, maximum: Any = 1000
) -> int | None:
    """Clamp a temperature in tenths of a degree to the module range."""
    try:
        raw = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    try:
        lower = int(round(float(minimum)))
    except (TypeError, ValueError):
        lower = 0
    try:
        upper = int(round(float(maximum)))
    except (TypeError, ValueError):
        upper = 1000
    if upper < lower:
        upper = lower
    return max(lower, min(upper, raw))


def error_is_recent(
    last_error_at: str | None,
    now: datetime | None = None,
    window_seconds: int = 300,
) -> bool:
    """Return True when the error timestamp is within the health window."""
    if not last_error_at:
        return False
    try:
        occurred = datetime.fromisoformat(last_error_at)
    except ValueError:
        return False
    if occurred.tzinfo is None:
        occurred = occurred.replace(tzinfo=UTC)
    current = now or datetime.now(UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return (current - occurred).total_seconds() < window_seconds

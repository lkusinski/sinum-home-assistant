"""Pure helpers for Sinum camera devices."""

from __future__ import annotations

import base64
from typing import Any


def video_stream_source(device: dict[str, Any]) -> str | None:
    """Return an RTSP/HTTP source for a Sinum video device."""
    url = str(device.get("url") or "").strip()
    if not url:
        return None
    if url.lower().startswith(
        ("rtsp://", "rtsps://", "http://", "https://")
    ):
        return url
    ip = str(device.get("ip") or "").strip()
    if not ip:
        return None
    try:
        port = int(device.get("port") or 554)
    except (TypeError, ValueError):
        port = 554
    return f"rtsp://{ip}:{port}/{url.lstrip('/')}"


def decode_snapshot(payload: Any) -> bytes | None:
    """Decode the base64 JPEG payload returned by the snapshot endpoint."""
    if not isinstance(payload, str) or not payload:
        return None
    try:
        return base64.b64decode(payload)
    except (TypeError, ValueError):
        return None

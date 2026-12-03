"""Pure helpers for Home Assistant cover <-> Sinum cover mappings."""

from __future__ import annotations

from typing import Any

GATE_OPEN_STATES = ("open", "opening")
GATE_CLOSED_STATES = ("closed", "closing")

BLIND_DEVICE_LUA = (
    "function CustomDevice:onInit(reason)\n"
    '  if reason == "add" or reason == "import" then\n'
    "    self:addModules({\n"
    '      {type="blind_controller", uuid="blind-1", name="Roleta"}\n'
    "    })\n"
    "  end\n"
    '  self:setValue("status", "online")\n'
    "end\n"
    "function CustomDevice:onModuleChanged(uuid, param, value)\n"
    "  local module = self:getModule(uuid)\n"
    "  if module == nil then return end\n"
    '  module:updateProperties({status = "online"})\n'
    '  if param == "target_opening" then\n'
    "    module:updateProperties({current_opening = value})\n"
    "  end\n"
    "  if param == \"target_tilt\" then\n"
    "    module:updateProperties({current_tilt = value})\n"
    "  end\n"
    "end\n"
    "function CustomDevice:onEvent(event)\n"
    '  self:setValue("status", "online")\n'
    "end\n"
)


def _as_int(value: Any, default: int | None = None) -> int | None:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def ha_cover_position(state: Any) -> int | None:
    """Return the desired HA cover position as 0-100 or None."""
    attrs = getattr(state, "attributes", None) or {}
    raw = attrs.get("current_position")
    if raw is None:
        raw = attrs.get("position")
    position = _as_int(raw)
    if position is not None:
        return max(0, min(100, position))
    status = getattr(state, "state", None)
    if status in GATE_OPEN_STATES:
        return 100
    if status in GATE_CLOSED_STATES:
        return 0
    return None


def ha_cover_desired(state: Any) -> dict[str, Any]:
    """Return a normalized cover payload for HA -> Sinum sync."""
    position = ha_cover_position(state)
    if position is None:
        return {}
    return {"position": position}


def sinum_blind_values(module: dict[str, Any]) -> dict[str, Any]:
    """Return normalized values from a Sinum blind_controller module."""
    target = _as_int(module.get("target_opening"), 0)
    current = _as_int(module.get("current_opening"), 0)
    tilt = _as_int(module.get("target_tilt"))
    values: dict[str, Any] = {
        "position": max(0, min(100, target or 0)),
        "current_position": max(0, min(100, current or 0)),
    }
    if tilt is not None:
        values["tilt"] = max(0, min(100, tilt))
    return values


def blind_ha_position(values: dict[str, Any]) -> int | None:
    """Return the best current position for a Home Assistant cover."""
    raw = values.get("current_position")
    if not isinstance(raw, (int, float)):
        raw = values.get("position")
    if not isinstance(raw, (int, float)):
        return None
    return max(0, min(100, int(round(float(raw)))))


def sinum_gate_values(device: dict[str, Any]) -> dict[str, Any]:
    """Return normalized values from a Sinum virtual gate."""
    state = str(device.get("state") or "")
    allowed = {
        "open",
        "opening",
        "closed",
        "closing",
        "no_move",
        "moving",
    }
    return {"state": state if state in allowed else "no_move"}


def gate_position(state: str) -> int | None:
    """Translate a Sinum gate state to a 0-100 HA cover position."""
    if state in GATE_OPEN_STATES:
        return 100
    if state in GATE_CLOSED_STATES:
        return 0
    return None


def gate_command(state: Any) -> str | None:
    """Translate an HA cover state to a Sinum gate command."""
    status = getattr(state, "state", None)
    if status in GATE_OPEN_STATES:
        return "full_open"
    if status in GATE_CLOSED_STATES:
        return "close"
    return None

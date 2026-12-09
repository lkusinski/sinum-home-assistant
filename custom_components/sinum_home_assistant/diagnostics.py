"""Diagnostics support for the Sinum Home Assistant integration."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.redact import async_redact_data

from .const import (
    CONF_API_TOKEN,
    CONF_CONNECTION_MODE,
    CONF_DEVICE_ID,
    CONF_EMAIL,
    CONF_HOST,
    CONF_REFRESH_TOKEN,
    DEFAULT_CONNECTION_MODE,
)

TO_REDACT = {
    CONF_API_TOKEN,
    CONF_EMAIL,
    CONF_DEVICE_ID,
    CONF_REFRESH_TOKEN,
    "password",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return safe diagnostics for a Sinum config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data
    bridge = getattr(coordinator, "bridge", None)
    local_stream = getattr(coordinator, "local_stream", None)
    bridge_info: dict[str, Any] = {"enabled": bridge is not None}
    if bridge is not None:
        bridge_info.update(
            {
                "mapping_count": bridge.mapping_count,
                "label": bridge.options.label,
                "room_id": bridge.options.room_id,
                "health": bridge.health_snapshot(),
            }
        )

    device_counts = {
        group: len(items)
        for group, items in data.device_groups.items()
    }
    parent_counts = {
        group: len(items)
        for group, items in data.parent_groups.items()
    }
    return {
        "entry": {
            "title": entry.title,
            "version": entry.version,
            "minor_version": entry.minor_version,
            "connection_mode": entry.data.get(
                CONF_CONNECTION_MODE, DEFAULT_CONNECTION_MODE
            ),
            "host": entry.data.get(CONF_HOST),
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "update_interval_seconds": (
                coordinator.update_interval.total_seconds()
                if coordinator.update_interval is not None
                else None
            ),
            "rooms": len(data.rooms),
            "device_counts": device_counts,
            "parent_counts": parent_counts,
            "schedules": len(data.schedules),
            "scenes": len(data.scenes),
            "automations": len(data.automations),
            "weather": data.weather is not None,
            "maintenance": data.maintenance,
            "energy_center": {
                key: value is not None
                for key, value in data.energy_center.items()
            },
            "custom_modules": len(data.custom_modules),
            "cameras": len(data.device_groups.get("video", {})),
            "custom_module_types": {
                module_type: sum(
                    1
                    for module in data.custom_modules.values()
                    if module.get("type") == module_type
                )
                for module_type in sorted(
                    {
                        str(module.get("type") or "")
                        for module in data.custom_modules.values()
                    }
                )
            },
        },
        "bridge": bridge_info,
        "local_stream": (
            local_stream.snapshot() if local_stream is not None else None
        ),
    }

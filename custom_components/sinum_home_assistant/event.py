"""Event platform for Sinum WTP buttons."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import SinumHomeAssistantCoordinator
from .entity import SinumDeviceEntity, wtp_device_info

PARALLEL_UPDATES = 0


class SinumButtonEvent(SinumDeviceEntity, EventEntity):
    """Physical WTP button exposed as an event entity."""

    _attr_name = None
    _attr_event_types = ["pressed"]

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, "wtp"
        )
        device = self._device()
        self._last_action = device.get("action")
        self._last_count = device.get("buttons_count")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "action": device.get("action"),
                "buttons_count": device.get("buttons_count"),
            }
        )
        return attrs

    def _handle_coordinator_update(self) -> None:
        device = self._device()
        action = device.get("action")
        count = device.get("buttons_count")
        if action != self._last_action or count != self._last_count:
            self._last_action = action
            self._last_count = count
            if action:
                self._trigger_event(
                    "pressed",
                    {"action": action, "buttons_count": count},
                )
        super()._handle_coordinator_update()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    data = coordinator.data
    entities: list[EventEntity] = []
    for device_id, device in data.wtp.items():
        if device.get("type") != "button":
            continue
        parent = data.parents_wtp.get(device.get("parent_id"))
        entities.append(
            SinumButtonEvent(
                coordinator,
                wtp_device_info(entry.entry_id, device, parent, data),
                f"wtp_{device_id}_event",
                device_id,
            )
        )
    async_add_entities(entities)

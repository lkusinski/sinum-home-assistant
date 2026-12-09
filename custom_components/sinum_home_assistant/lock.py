"""Lock platform for Sinum Home Assistant (virtual wickets)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.lock import LockEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SinumHomeAssistantError
from .coordinator import SinumHomeAssistantCoordinator
from .entity import SinumDeviceEntity, virtual_device_info

PARALLEL_UPDATES = 1


class SinumWicketLock(SinumDeviceEntity, LockEntity):
    """Sinum virtual wicket (electric strike) exposed as a lock."""

    _attr_name = None

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, "virtual"
        )

    @property
    def is_locked(self) -> bool | None:
        state = self._device().get("state")
        if state in ("locked", "closed"):
            return True
        if state in ("unlocked", "open"):
            return False
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "wicket_state": device.get("state"),
                "unlock_duration": device.get("unlock_duration"),
                "associations": device.get("associations"),
            }
        )
        return attrs

    async def async_lock(self, **kwargs: Any) -> None:
        await self._async_command("lock")

    async def async_unlock(self, **kwargs: Any) -> None:
        await self._async_command("unlock")

    async def _async_command(self, command: str) -> None:
        try:
            await self.coordinator.client.async_post(
                f"devices/virtual/{self._device_id}/command/{command}", {}
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot control Sinum wicket: {err}"
            ) from err
        await self.coordinator.async_request_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    data = coordinator.data
    entities: list[LockEntity] = []
    for device_id, device in data.virtual.items():
        if device.get("type") != "wicket":
            continue
        entities.append(
            SinumWicketLock(
                coordinator,
                virtual_device_info(entry.entry_id, device, data),
                f"virtual_{device_id}_lock",
                device_id,
            )
        )
    async_add_entities(entities)

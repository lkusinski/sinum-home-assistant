"""Scene platform for Sinum Home Assistant."""

from __future__ import annotations

from typing import Any

from homeassistant.components.scene import Scene
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SinumHomeAssistantError
from .coordinator import SinumHomeAssistantCoordinator
from .entity import hub_device_info

PARALLEL_UPDATES = 1


class SinumScene(Scene):
    """A native Sinum scene exposed as a Home Assistant scene."""

    _attr_has_entity_name = False

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        scene: dict[str, Any],
        device_info: Any,
    ) -> None:
        self.coordinator = coordinator
        self._scene_id = int(scene["id"])
        self._attr_name = str(
            scene.get("name") or f"Scena {self._scene_id}"
        ).strip()
        self._attr_unique_id = (
            f"{coordinator.config_entry.entry_id}_scene_{self._scene_id}"
        )
        self._attr_device_info = device_info
        self._attr_icon = "mdi:palette"

    @property
    def available(self) -> bool:
        scene = self.coordinator.data.scenes.get(self._scene_id)
        if scene is None:
            return False
        return (
            bool(scene.get("enabled", True))
            and not bool(scene.get("banned"))
            and self.coordinator.last_update_success
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        scene = self.coordinator.data.scenes.get(self._scene_id, {})
        return {
            "sinum_id": self._scene_id,
            "sinum_type": scene.get("type"),
            "enabled": scene.get("enabled"),
            "banned": scene.get("banned"),
            "room_id": scene.get("room_id"),
        }

    async def async_activate(self, **kwargs: Any) -> None:
        try:
            await self.coordinator.client.async_post(
                f"scenes/{self._scene_id}/command/activate", {}
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot activate Sinum scene: {err}"
            ) from err
        await self.coordinator.async_request_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    data = coordinator.data
    device_info = hub_device_info(entry.entry_id, data)
    async_add_entities(
        [
            SinumScene(coordinator, scene, device_info)
            for scene in data.scenes.values()
        ]
    )

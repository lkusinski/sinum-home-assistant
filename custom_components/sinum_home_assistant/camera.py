"""Camera platform for Sinum Home Assistant."""

from __future__ import annotations

import inspect
from typing import Any

from homeassistant.components.camera import Camera, CameraEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SinumHomeAssistantError
from .camera_utils import decode_snapshot, video_stream_source
from .coordinator import SinumHomeAssistantCoordinator
from .entity import SinumDeviceEntity, generic_device_info

PARALLEL_UPDATES = 0

_ASYNC_STREAM_SOURCE = inspect.iscoroutinefunction(
    getattr(Camera, "stream_source", None)
)


class SinumCamera(SinumDeviceEntity, Camera):
    """A Sinum video/ip camera exposed as a Home Assistant camera."""

    _attr_name = None
    _attr_supported_features = CameraEntityFeature.STREAM

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, "video"
        )
        Camera.__init__(self)
        self._attr_brand = "Sinum"
        self._attr_model = "IP camera"

    if _ASYNC_STREAM_SOURCE:

        async def stream_source(self) -> str | None:
            return video_stream_source(self._device())

    else:

        @property
        def stream_source(self) -> str | None:
            return video_stream_source(self._device())

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        try:
            data = await self.coordinator.client.async_get(
                f"devices/video/{self._device_id}/snapshot"
            )
        except SinumHomeAssistantError:
            return None
        payload = None
        if isinstance(data, dict):
            payload = (data.get("data") or {}).get("payload")
        return decode_snapshot(payload)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "ip": device.get("ip"),
                "port": device.get("port"),
                "url": device.get("url"),
                "video_type": device.get("video_type"),
                "parent_id": device.get("parent_id"),
            }
        )
        return attrs


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    data = coordinator.data
    entities: list[Camera] = []
    for device_id, device in data.device_groups.get("video", {}).items():
        if device.get("class") != "video":
            continue
        entities.append(
            SinumCamera(
                coordinator,
                generic_device_info(entry.entry_id, "video", device, data),
                f"video_{device_id}_camera",
                device_id,
            )
        )
    async_add_entities(entities)

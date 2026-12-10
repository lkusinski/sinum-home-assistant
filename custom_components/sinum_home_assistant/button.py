"""Button platform for Sinum radiator calibration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SinumHomeAssistantError
from .coordinator import SinumHomeAssistantCoordinator
from .entity import (
    SinumDeviceEntity,
    generic_device_info,
    wtp_device_info,
)

PARALLEL_UPDATES = 1


class SinumCalibrationButton(SinumDeviceEntity, ButtonEntity):
    """Calibration button for a radiator actuator."""

    _attr_name = "Kalibracja"
    _attr_icon = "mdi:tune-vertical"

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
        store: str,
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, store
        )
        self._command_path = (
            f"devices/wtp/{device_id}/command/calibration"
            if store == "wtp"
            else f"devices/custom-device-module/{device_id}"
            "/command/calibration"
        )

    async def async_press(self) -> None:
        try:
            await self.coordinator.client.async_post(
                self._command_path, {}
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot calibrate Sinum radiator: {err}"
            ) from err
        await self.coordinator.async_request_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    data = coordinator.data
    entities: list[ButtonEntity] = []

    for device_id, device in data.wtp.items():
        if device.get("type") != "radiator_actuator":
            continue
        parent = data.parents_wtp.get(device.get("parent_id"))
        entities.append(
            SinumCalibrationButton(
                coordinator,
                wtp_device_info(entry.entry_id, device, parent, data),
                f"wtp_{device_id}_calibration",
                device_id,
                "wtp",
            )
        )

    for module_id, module in data.custom_modules.items():
        if module.get("type") != "radiator_actuator":
            continue
        entities.append(
            SinumCalibrationButton(
                coordinator,
                generic_device_info(
                    entry.entry_id, "custom_device_module", module, data
                ),
                f"custom_module_{module_id}_calibration",
                module_id,
                "custom_device_module",
            )
        )

    async_add_entities(entities)

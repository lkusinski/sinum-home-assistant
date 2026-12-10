"""Number platform for Sinum radiator actuators."""

from __future__ import annotations

from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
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


def _number(value: Any, default: float) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return default


class SinumRadiatorNumber(SinumDeviceEntity, NumberEntity):
    """Radiator actuator valve opening (0-100%)."""

    _attr_name = "Otwarcie zaworu"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:valve"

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
        self._patch_path = (
            f"devices/wtp/{device_id}"
            if store == "wtp"
            else f"devices/custom-device-module/{device_id}"
        )

    @property
    def native_min_value(self) -> float:
        return _number(self._device().get("opening_minimum"), 0.0)

    @property
    def native_max_value(self) -> float:
        maximum = _number(self._device().get("opening_maximum"), 100.0)
        return max(maximum, self.native_min_value)

    @property
    def native_value(self) -> float | None:
        raw = self._device().get("opening")
        return float(raw) if isinstance(raw, (int, float)) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "opening_minimum": device.get("opening_minimum"),
                "opening_maximum": device.get("opening_maximum"),
                "emergency_opening": device.get("emergency_opening"),
                "valve_temperature": device.get("valve_temperature"),
                "battery": device.get("battery"),
                "signal": device.get("signal"),
            }
        )
        return attrs

    async def async_set_native_value(self, value: float) -> None:
        target = int(round(max(self.native_min_value, min(
            self.native_max_value, float(value)
        ))))
        try:
            await self.coordinator.client.async_patch(
                self._patch_path, {"opening": target}
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot set radiator opening: {err}"
            ) from err
        await self.coordinator.async_request_refresh()


class SinumAnalogOutputNumber(SinumDeviceEntity, NumberEntity):
    """Custom-device analog output value."""

    _attr_name = "Wartość"
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX
    _attr_icon = "mdi:analog"

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
    ) -> None:
        super().__init__(
            coordinator,
            device_info,
            unique_key,
            device_id,
            "custom_device_module",
        )

    @property
    def native_min_value(self) -> float:
        return _number(self._device().get("value_minimum"), 0.0)

    @property
    def native_max_value(self) -> float:
        maximum = _number(self._device().get("value_maximum"), 100.0)
        return max(maximum, self.native_min_value)

    @property
    def native_value(self) -> float | None:
        raw = self._device().get("value")
        return float(raw) if isinstance(raw, (int, float)) else None

    @property
    def native_unit_of_measurement(self) -> str | None:
        unit = self._device().get("unit")
        return str(unit) if unit else None

    async def async_set_native_value(self, value: float) -> None:
        target = int(round(max(self.native_min_value, min(
            self.native_max_value, float(value)
        ))))
        try:
            await self.coordinator.client.async_post(
                f"devices/custom-device-module/{self._device_id}"
                "/command/set_value",
                {"set_value": target},
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot set analog output: {err}"
            ) from err
        await self.coordinator.async_request_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    data = coordinator.data
    entities: list[NumberEntity] = []

    for device_id, device in data.wtp.items():
        if device.get("type") != "radiator_actuator":
            continue
        parent = data.parents_wtp.get(device.get("parent_id"))
        entities.append(
            SinumRadiatorNumber(
                coordinator,
                wtp_device_info(entry.entry_id, device, parent, data),
                f"wtp_{device_id}_opening",
                device_id,
                "wtp",
            )
        )

    for module_id, module in data.custom_modules.items():
        if module.get("type") != "analog_output":
            continue
        entities.append(
            SinumAnalogOutputNumber(
                coordinator,
                generic_device_info(
                    entry.entry_id, "custom_device_module", module, data
                ),
                f"custom_module_{module_id}_value",
                module_id,
            )
        )

    for module_id, module in data.custom_modules.items():
        if module.get("type") != "radiator_actuator":
            continue
        entities.append(
            SinumRadiatorNumber(
                coordinator,
                generic_device_info(
                    entry.entry_id, "custom_device_module", module, data
                ),
                f"custom_module_{module_id}_opening",
                module_id,
                "custom_device_module",
            )
        )

    async_add_entities(entities)

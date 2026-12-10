"""Fan platform for Sinum Home Assistant."""

from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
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

WTP_GEAR_PERCENT = {1: 33, 2: 66, 3: 100}
SBUS_GEAR_PERCENT = {"first": 33, "second": 66, "third": 100}


def _sbus_gear(device: dict[str, Any]) -> str:
    fan = device.get("fan") or {}
    relay = fan.get("relay_fan") or {}
    return str(relay.get("current_gear") or fan.get("manual_fan_gear") or "")


def _wtp_gear(device: dict[str, Any]) -> int:
    for gear in (3, 2, 1):
        if (device.get(f"gear_{gear}") or {}).get("state"):
            return gear
    return 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sinum fan coils."""
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    entities: list[SinumFan] = []
    for group in ("wtp", "sbus"):
        for device_id, device in coordinator.data.device_groups.get(
            group, {}
        ).items():
            if device.get("type") != "fan_coil":
                continue
            if group == "wtp":
                parent_id = device.get("parent_id")
                parent = (
                    coordinator.data.parents_wtp.get(parent_id)
                    if isinstance(parent_id, int)
                    else None
                )
                info = wtp_device_info(
                    entry.entry_id, device, parent, coordinator.data
                )
            else:
                info = generic_device_info(
                    entry.entry_id, group, device, coordinator.data
                )
            entities.append(
                SinumFan(
                    coordinator,
                    info,
                    f"{group}_{device_id}_fan",
                    device_id,
                    group,
                    device,
                )
            )
    async_add_entities(entities)


class SinumFan(SinumDeviceEntity, FanEntity):
    """A WTP or SBus fan coil."""

    _attr_name = None
    _attr_icon = "mdi:fan"

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
        group: str,
        device: dict[str, Any],
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, group
        )
        self._group = group
        self._initial_device = device
        self._attr_supported_features = (
            FanEntityFeature.TURN_ON
            | FanEntityFeature.TURN_OFF
            | FanEntityFeature.PRESET_MODE
            if group == "sbus"
            else FanEntityFeature(0)
        )
        if group == "sbus":
            self._attr_preset_modes = ["boost"]

    @property
    def is_on(self) -> bool:
        device = self._device() or self._initial_device
        if self._group == "sbus":
            return str(device.get("state") or "off") != "off"
        return bool(device.get("valve_state")) or _wtp_gear(device) > 0

    @property
    def percentage(self) -> int | None:
        device = self._device() or self._initial_device
        if self._group == "sbus":
            return SBUS_GEAR_PERCENT.get(_sbus_gear(device))
        gear = _wtp_gear(device)
        return WTP_GEAR_PERCENT.get(gear) if gear else 0

    @property
    def preset_mode(self) -> str | None:
        device = self._device() or self._initial_device
        if self._group == "sbus" and device.get("state") == "boost_active":
            return "boost"
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device() or self._initial_device
        if self._group == "sbus":
            attrs.update(
                {
                    "sinum_state": device.get("state"),
                    "work_mode": device.get("work_mode"),
                    "fan_operation_mode": device.get("fan_operation_mode"),
                    "profile_type": device.get("profile_type"),
                    "fan_gear": _sbus_gear(device),
                }
            )
        else:
            attrs.update(
                {
                    "valve_state": device.get("valve_state"),
                    "fan_gear": _wtp_gear(device),
                    "gear_1": (device.get("gear_1") or {}).get("state"),
                    "gear_2": (device.get("gear_2") or {}).get("state"),
                    "gear_3": (device.get("gear_3") or {}).get("state"),
                }
            )
        return attrs

    async def _async_command(self, command: str) -> None:
        try:
            await self.coordinator.client.async_post(
                f"devices/{self._group}/{self._device_id}/command/{command}",
                {},
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_refresh()

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        if self._group != "sbus":
            raise HomeAssistantError("This fan coil is read-only")
        await self._async_command("turn_on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self._group != "sbus":
            raise HomeAssistantError("This fan coil is read-only")
        await self._async_command("turn_off")

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        if self._group != "sbus" or preset_mode != "boost":
            raise HomeAssistantError("Unsupported fan preset")
        await self._async_command("force_boost_mode")

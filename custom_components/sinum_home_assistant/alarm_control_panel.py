"""Alarm control panel platform for Sinum Home Assistant."""

from __future__ import annotations

from typing import Any

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
    CodeFormat,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SinumHomeAssistantError
from .coordinator import SinumHomeAssistantCoordinator
from .entity import SinumDeviceEntity, generic_device_info

PARALLEL_UPDATES = 1

STORE = "alarm_system"
API_CLASS = "alarm-system"

ZONE_STATES = {
    "armed": AlarmControlPanelState.ARMED_AWAY,
    "disarmed": AlarmControlPanelState.DISARMED,
    "entry_time": AlarmControlPanelState.PENDING,
    "exit_time": AlarmControlPanelState.ARMING,
    "violated": AlarmControlPanelState.TRIGGERED,
    "fire": AlarmControlPanelState.TRIGGERED,
    "emergency": AlarmControlPanelState.TRIGGERED,
    "flooding": AlarmControlPanelState.TRIGGERED,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sinum alarm zones."""
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    zones = coordinator.data.device_groups.get(STORE, {})
    entities = [
        SinumAlarmZone(
            coordinator,
            generic_device_info(entry.entry_id, STORE, device, coordinator.data),
            f"{STORE}_{device_id}_alarm",
            device_id,
            device,
        )
        for device_id, device in zones.items()
        if device.get("type") == "alarm_zone"
    ]
    async_add_entities(entities)


class SinumAlarmZone(SinumDeviceEntity, AlarmControlPanelEntity):
    """A Satel alarm zone exposed as an alarm control panel."""

    _attr_name = None
    _attr_code_format = CodeFormat.NUMBER
    _attr_code_arm_required = True
    _attr_supported_features = (
        AlarmControlPanelEntityFeature.ARM_AWAY
        | AlarmControlPanelEntityFeature.ARM_HOME
    )
    _attr_icon = "mdi:shield-home"

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
        device: dict[str, Any],
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, STORE
        )
        self._initial_device = device

    @property
    def alarm_state(self) -> AlarmControlPanelState | None:
        device = self._device() or self._initial_device
        zone_status = str(device.get("zone_status") or "")
        if zone_status in ZONE_STATES:
            return ZONE_STATES[zone_status]
        return (
            AlarmControlPanelState.ARMED_AWAY
            if device.get("armed")
            else AlarmControlPanelState.DISARMED
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device() or self._initial_device
        attrs.update(
            {
                "zone_status": device.get("zone_status"),
                "armed": device.get("armed"),
                "violated": device.get("violated"),
                "parent_id": device.get("parent_id"),
            }
        )
        return attrs

    async def _async_command(self, command: str, payload: dict[str, Any]) -> None:
        try:
            await self.coordinator.client.async_post(
                f"devices/{API_CLASS}/{self._device_id}/command/{command}",
                payload,
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_refresh()

    async def async_alarm_arm_away(self, code: str | None = None) -> None:
        if not code:
            raise HomeAssistantError("A PIN code is required to arm the zone")
        await self._async_command("arm", {"arm": code})

    async def async_alarm_arm_home(self, code: str | None = None) -> None:
        if not code:
            raise HomeAssistantError("A PIN code is required to arm the zone")
        await self._async_command(
            "arm_in_mode",
            {"arm_in_mode": {"pin_code": code, "mode": 1}},
        )

    async def async_alarm_disarm(self, code: str | None = None) -> None:
        if not code:
            raise HomeAssistantError("A PIN code is required to disarm the zone")
        await self._async_command("disarm", {"disarm": code})

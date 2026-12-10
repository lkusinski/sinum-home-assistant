"""Switch platform for Sinum Home Assistant."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SinumHomeAssistantError
from .coordinator import SinumHomeAssistantCoordinator
from .data import is_managed_relay
from .entity import (
    SinumDeviceEntity,
    SinumHomeAssistantEntity,
    generic_device_info,
    hub_device_info,
    virtual_device_info,
    wtp_device_info,
)

PARALLEL_UPDATES = 1


class SinumRelaySwitch(SinumDeviceEntity, SwitchEntity):
    """WTP relay exposed as a switch."""

    _attr_name = None
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
        device_class: str = "wtp",
        store: str = "wtp",
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, store
        )
        self._device_class = device_class

    @property
    def is_on(self) -> bool | None:
        state = self._device().get("state")
        return state if isinstance(state, bool) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "work_mode": device.get("work_mode"),
                "timeout": device.get("timeout"),
                "timeout_enabled": device.get("timeout_enabled"),
                "inverted": device.get("inverted"),
                "address": device.get("address"),
                "parent_id": device.get("parent_id"),
                "time_since_state_change": device.get(
                    "time_since_state_change"
                ),
                "sinum_labels": device.get("labels"),
            }
        )
        return attrs

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_state(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_state(False)

    async def _async_set_state(self, state: bool) -> None:
        try:
            if self._device_class == "custom_device_module":
                command = "turn_on" if state else "turn_off"
                await self.coordinator.client.async_post(
                    f"devices/custom-device-module/{self._device_id}"
                    f"/command/{command}",
                    {},
                )
            else:
                await self.coordinator.client.async_patch_device(
                    self._device_class, self._device_id, {"state": state}
                )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(f"Cannot set relay state: {err}") from err
        await self.coordinator.async_refresh()


class SinumAutomationSwitch(SinumHomeAssistantEntity, SwitchEntity):
    """A native Sinum automation exposed as an enabled/disabled switch."""

    _attr_has_entity_name = False
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:robot"

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        automation_id: int,
    ) -> None:
        super().__init__(
            coordinator, device_info, f"automation_{automation_id}_switch"
        )
        self._automation_id = automation_id
        automation = coordinator.data.automations.get(automation_id, {})
        self._attr_name = str(
            automation.get("name") or f"Automacja {automation_id}"
        ).strip()

    @property
    def available(self) -> bool:
        return (
            self.coordinator.last_update_success
            and self._automation_id in self.coordinator.data.automations
        )

    @property
    def is_on(self) -> bool | None:
        automation = self.coordinator.data.automations.get(
            self._automation_id
        )
        if automation is None:
            return None
        return bool(automation.get("enabled")) and not bool(
            automation.get("banned")
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        automation = self.coordinator.data.automations.get(
            self._automation_id, {}
        )
        return {
            "sinum_id": self._automation_id,
            "sinum_type": automation.get("type"),
            "banned": automation.get("banned"),
            "ban_reason": automation.get("ban_reason"),
            "error_counter": automation.get("error_counter"),
            "max_execution_time": automation.get("max_execution_time"),
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_enabled(False)

    async def _async_set_enabled(self, enabled: bool) -> None:
        command = "enable" if enabled else "disable"
        try:
            await self.coordinator.client.async_post(
                f"automations/{self._automation_id}/command/{command}", {}
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot change Sinum automation: {err}"
            ) from err
        await self.coordinator.async_refresh()


class SinumRelayIntegratorSwitch(SinumDeviceEntity, SwitchEntity):
    """Sinum virtual relay integrator exposed as a switch."""

    _attr_name = None
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:electric-switch"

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
    def is_on(self) -> bool | None:
        state = self._device().get("state")
        return state if isinstance(state, bool) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "blind_duration": device.get("blind_duration"),
                "associations": device.get("associations"),
            }
        )
        return attrs

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_command("turn_on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_command("turn_off")

    async def _async_command(self, command: str) -> None:
        try:
            await self.coordinator.client.async_post(
                f"devices/virtual/{self._device_id}/command/{command}", {}
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot control Sinum relay integrator: {err}"
            ) from err
        await self.coordinator.async_refresh()


class SinumModbusChargerSwitch(SinumDeviceEntity, SwitchEntity):
    """Start/stop a Modbus car charger."""

    _attr_name = "Ładowanie"
    _attr_icon = "mdi:ev-station"

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, "modbus"
        )

    @property
    def is_on(self) -> bool:
        return self._device().get("state") == "charging"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "charger_state": device.get("state"),
                "charger_error": device.get("error"),
                "charge_time": device.get("charge_time"),
            }
        )
        return attrs

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_command("start_charge")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_command("stop_charge")

    async def _async_command(self, command: str) -> None:
        try:
            await self.coordinator.client.async_post(
                f"devices/modbus/{self._device_id}/command/{command}", {}
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot control car charger: {err}"
            ) from err
        await self.coordinator.async_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    data = coordinator.data
    entities: list[SwitchEntity] = []

    for device_id, device in data.wtp.items():
        if device.get("type") != "relay":
            continue
        if is_managed_relay(device):
            continue
        parent = data.parents_wtp.get(device.get("parent_id"))
        entities.append(
            SinumRelaySwitch(
                coordinator,
                wtp_device_info(entry.entry_id, device, parent, data),
                f"wtp_{device_id}_switch",
                device_id,
            )
        )

    for group, group_devices in data.device_groups.items():
        if group in ("wtp", "virtual", "system_module"):
            continue
        for device_id, device in group_devices.items():
            if device.get("type") != "relay" or is_managed_relay(device):
                continue
            entities.append(
                SinumRelaySwitch(
                    coordinator,
                    generic_device_info(
                        entry.entry_id, group, device, data
                    ),
                    f"{group}_{device_id}_switch",
                    device_id,
                    device_class=group,
                    store=group,
                )
            )

    for device_id, device in data.virtual.items():
        if device.get("type") != "relay_integrator":
            continue
        entities.append(
            SinumRelayIntegratorSwitch(
                coordinator,
                virtual_device_info(entry.entry_id, device, data),
                f"virtual_{device_id}_switch",
                device_id,
            )
        )

    automation_info = hub_device_info(entry.entry_id, data)
    for automation_id in data.automations:
        entities.append(
            SinumAutomationSwitch(
                coordinator, automation_info, automation_id
            )
        )

    for device_id, device in data.device_groups.get("modbus", {}).items():
        if device.get("type") != "car_charger":
            continue
        entities.append(
            SinumModbusChargerSwitch(
                coordinator,
                generic_device_info(
                    entry.entry_id, "modbus", device, data
                ),
                f"modbus_{device_id}_charger",
                device_id,
            )
        )

    async_add_entities(entities)

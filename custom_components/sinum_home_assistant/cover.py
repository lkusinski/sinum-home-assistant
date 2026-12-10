"""Cover platform for Sinum Home Assistant."""

from __future__ import annotations

from typing import Any

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SinumHomeAssistantError
from .coordinator import SinumHomeAssistantCoordinator
from .entity import (
    SinumDeviceEntity,
    generic_device_info,
    virtual_device_info,
    wtp_device_info,
)

PARALLEL_UPDATES = 1


def _position(value: Any) -> int | None:
    try:
        return max(0, min(100, int(round(float(value)))))
    except (TypeError, ValueError):
        return None


class SinumBlindCover(SinumDeviceEntity, CoverEntity):
    """Sinum blind controller exposed as a Home Assistant cover."""

    _attr_name = None
    _attr_device_class = CoverDeviceClass.BLIND

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
        device_class: str = "wtp",
        store: str = "wtp",
        has_tilt: bool = False,
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, store
        )
        self._device_class = device_class
        self._has_tilt = has_tilt
        features = (
            CoverEntityFeature.OPEN
            | CoverEntityFeature.CLOSE
            | CoverEntityFeature.SET_POSITION
            | CoverEntityFeature.STOP
        )
        if has_tilt:
            features |= CoverEntityFeature.SET_TILT_POSITION
        self._attr_supported_features = features

    @property
    def current_cover_position(self) -> int | None:
        return _position(self._device().get("current_opening"))

    @property
    def current_cover_tilt_position(self) -> int | None:
        if not self._has_tilt:
            return None
        return _position(self._device().get("current_tilt"))

    @property
    def is_closed(self) -> bool | None:
        position = self.current_cover_position
        if position is None:
            return None
        return position == 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "target_opening": device.get("target_opening"),
                "current_tilt": device.get("current_tilt"),
                "target_tilt": device.get("target_tilt"),
                "window_covering_type": device.get("window_covering_type"),
                "lift_control_mode": device.get("lift_control_mode"),
                "open_duration": device.get("open_duration"),
                "close_duration": device.get("close_duration"),
                "tilt_range": device.get("tilt_range"),
            }
        )
        return attrs

    async def async_open_cover(self, **kwargs: Any) -> None:
        await self._async_set_position(100)

    async def async_close_cover(self, **kwargs: Any) -> None:
        await self._async_set_position(0)

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        position = _position(kwargs.get("position"))
        if position is None:
            return
        await self._async_set_position(position)

    async def async_stop_cover(self, **kwargs: Any) -> None:
        await self._async_command("stop")

    async def async_set_cover_tilt_position(self, **kwargs: Any) -> None:
        tilt = _position(kwargs.get("tilt_position"))
        if tilt is None:
            return
        await self._async_patch({"target_tilt": tilt})

    async def _async_set_position(self, position: int) -> None:
        await self._async_patch({"target_opening": position})

    async def _async_patch(self, payload: dict[str, Any]) -> None:
        try:
            await self.coordinator.client.async_patch_device(
                self._device_class, self._device_id, payload
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot control Sinum blind: {err}"
            ) from err
        await self.coordinator.async_request_refresh()

    async def _async_command(self, command: str) -> None:
        try:
            await self.coordinator.client.async_post(
                f"devices/{self._device_class}/{self._device_id}"
                f"/command/{command}",
                {},
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot control Sinum blind: {err}"
            ) from err
        await self.coordinator.async_request_refresh()


class SinumGateCover(SinumDeviceEntity, CoverEntity):
    """Sinum virtual gate exposed as a Home Assistant cover."""

    _attr_name = None
    _attr_device_class = CoverDeviceClass.GATE
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
    )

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
    def _gate_state(self) -> str:
        return str(self._device().get("state") or "no_move")

    @property
    def _has_close_sensor(self) -> bool:
        associations = self._device().get("associations") or {}
        sensor = associations.get("close_status_sensor") or {}
        return bool(sensor.get("id"))

    @property
    def is_closed(self) -> bool | None:
        state = self._gate_state
        if state == "closed":
            return True
        if state in ("open", "opening"):
            return False
        return None

    @property
    def is_opening(self) -> bool:
        return self._gate_state == "opening"

    @property
    def is_closing(self) -> bool:
        return self._gate_state == "closing"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "gate_state": device.get("state"),
                "stopped_state": device.get("stopped_state"),
                "partial_movement": device.get("partial_movement"),
                "operating_logic": device.get("operating_logic"),
                "full_move_duration": device.get("full_move_duration"),
                "partial_move_duration": device.get("partial_move_duration"),
                "associations": device.get("associations"),
            }
        )
        return attrs

    async def async_open_cover(self, **kwargs: Any) -> None:
        await self._async_command(
            "full_open" if self._has_close_sensor else "full_move"
        )

    async def async_close_cover(self, **kwargs: Any) -> None:
        await self._async_command(
            "close" if self._has_close_sensor else "full_move"
        )

    async def async_stop_cover(self, **kwargs: Any) -> None:
        await self._async_command("stop")

    async def _async_command(self, command: str) -> None:
        try:
            await self.coordinator.client.async_post(
                f"devices/virtual/{self._device_id}/command/{command}", {}
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot control Sinum gate: {err}"
            ) from err
        await self.coordinator.async_request_refresh()


class SinumBlindIntegratorCover(SinumDeviceEntity, CoverEntity):
    """Sinum virtual blind controller integrator exposed as a cover."""

    _attr_name = None
    _attr_device_class = CoverDeviceClass.BLIND

    def __init__(
        self,
        coordinator: SinumHomeAssistantCoordinator,
        device_info: Any,
        unique_key: str,
        device_id: int,
        has_tilt: bool,
    ) -> None:
        super().__init__(
            coordinator, device_info, unique_key, device_id, "virtual"
        )
        self._has_tilt = has_tilt
        features = (
            CoverEntityFeature.OPEN
            | CoverEntityFeature.CLOSE
            | CoverEntityFeature.SET_POSITION
            | CoverEntityFeature.STOP
        )
        if has_tilt:
            features |= CoverEntityFeature.SET_TILT_POSITION
        self._attr_supported_features = features

    @property
    def current_cover_position(self) -> int | None:
        return _position(self._device().get("last_set_target_opening"))

    @property
    def current_cover_tilt_position(self) -> int | None:
        if not self._has_tilt:
            return None
        return _position(self._device().get("last_set_target_tilt"))

    @property
    def is_closed(self) -> bool | None:
        device = self._device()
        if device.get("lift_position_description") == "all_closed":
            return True
        position = self.current_cover_position
        if position is None:
            return None
        return position == 0

    @property
    def is_opening(self) -> bool:
        device = self._device()
        position = self.current_cover_position
        return bool(device.get("action_in_progress")) and (
            position is None or position > 0
        )

    @property
    def is_closing(self) -> bool:
        device = self._device()
        return bool(device.get("action_in_progress")) and (
            self.current_cover_position == 0
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(super().extra_state_attributes)
        device = self._device()
        attrs.update(
            {
                "last_set_target_opening": device.get(
                    "last_set_target_opening"
                ),
                "last_set_target_tilt": device.get("last_set_target_tilt"),
                "action_in_progress": device.get("action_in_progress"),
                "lift_position_description": device.get(
                    "lift_position_description"
                ),
                "tilt_position_description": device.get(
                    "tilt_position_description"
                ),
                "associations": device.get("associations"),
            }
        )
        return attrs

    async def async_open_cover(self, **kwargs: Any) -> None:
        await self._async_command("open", {"open": 100})

    async def async_close_cover(self, **kwargs: Any) -> None:
        await self._async_command("down")

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        position = _position(kwargs.get("position"))
        if position is None:
            return
        await self._async_command("open", {"open": position})

    async def async_stop_cover(self, **kwargs: Any) -> None:
        await self._async_command("stop")

    async def async_set_cover_tilt_position(self, **kwargs: Any) -> None:
        tilt = _position(kwargs.get("tilt_position"))
        if tilt is None:
            return
        await self._async_command("tilt", {"tilt": tilt})

    async def _async_command(
        self, command: str, payload: dict[str, Any] | None = None
    ) -> None:
        try:
            await self.coordinator.client.async_post(
                f"devices/virtual/{self._device_id}/command/{command}",
                payload or {},
            )
        except SinumHomeAssistantError as err:
            raise HomeAssistantError(
                f"Cannot control Sinum blind integrator: {err}"
            ) from err
        await self.coordinator.async_request_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SinumHomeAssistantCoordinator = entry.runtime_data
    data = coordinator.data
    entities: list[CoverEntity] = []

    for device_id, device in data.wtp.items():
        if device.get("type") != "blind_controller":
            continue
        parent = data.parents_wtp.get(device.get("parent_id"))
        entities.append(
            SinumBlindCover(
                coordinator,
                wtp_device_info(entry.entry_id, device, parent, data),
                f"wtp_{device_id}_cover",
                device_id,
                has_tilt="percent_tilt_control"
                in (device.get("labels") or []),
            )
        )

    for group, group_devices in data.device_groups.items():
        if group in ("wtp", "virtual", "system_module"):
            continue
        for device_id, device in group_devices.items():
            if device.get("type") != "blind_controller":
                continue
            entities.append(
                SinumBlindCover(
                    coordinator,
                    generic_device_info(
                        entry.entry_id, group, device, data
                    ),
                    f"{group}_{device_id}_cover",
                    device_id,
                    device_class=group,
                    store=group,
                    has_tilt="percent_tilt_control"
                    in (device.get("labels") or []),
                )
            )

    for device_id, device in data.virtual.items():
        if device.get("type") != "blind_controller_integrator":
            continue
        entities.append(
            SinumBlindIntegratorCover(
                coordinator,
                virtual_device_info(entry.entry_id, device, data),
                f"virtual_{device_id}_cover",
                device_id,
                has_tilt="percent_tilt_control"
                in (device.get("labels") or []),
            )
        )

    for device_id, device in data.virtual.items():
        if device.get("type") != "gate":
            continue
        entities.append(
            SinumGateCover(
                coordinator,
                virtual_device_info(entry.entry_id, device, data),
                f"virtual_{device_id}_cover",
                device_id,
            )
        )

    async_add_entities(entities)

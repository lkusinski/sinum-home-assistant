"""Data update coordinator for Sinum Home Assistant."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    SinumAuthError,
    SinumHomeAssistantClient,
    SinumHomeAssistantError,
    SinumNotSupportedError,
)
from .const import (
    CONF_ENABLE_SCHEDULES,
    CONF_ENABLE_SYSTEM_MODULES,
    CONF_ENABLE_WEATHER,
    CONF_ENABLE_WTP_DIAGNOSTICS,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .data import SinumHomeAssistantData, build_data
from .transport import CLOUD, LOCAL, SinumTransportManager

_LOGGER = logging.getLogger(__name__)

INFO_CACHE_SECONDS = 300


class SinumHomeAssistantCoordinator(DataUpdateCoordinator[SinumHomeAssistantData]):
    """Poll the Sinum cloud and normalize the response."""

    config_entry: ConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: SinumHomeAssistantClient
    ) -> None:
        self.client = client
        self.options = dict(entry.options)
        self.enable_weather = bool(
            self.options.get(CONF_ENABLE_WEATHER, True)
        )
        self.enable_system_modules = bool(
            self.options.get(CONF_ENABLE_SYSTEM_MODULES, True)
        )
        self.enable_schedules = bool(
            self.options.get(CONF_ENABLE_SCHEDULES, True)
        )
        self.enable_wtp_diagnostics = bool(
            self.options.get(CONF_ENABLE_WTP_DIAGNOSTICS, False)
        )
        self._info: dict[str, Any] = {}
        self._info_at = 0.0
        self._energy_center: dict[str, Any] = {}
        self._energy_at = 0.0
        self._known_keys: set[tuple[str, int]] | None = None
        self._reload_requested = False
        self.transport: SinumTransportManager | None = None
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=int(
                    self.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
                )
            ),
        )

    async def _async_info(self) -> dict[str, Any]:
        if self._info and time.monotonic() - self._info_at < INFO_CACHE_SECONDS:
            return self._info
        info = await self.client.async_get_info()
        if info:
            self._info = info
            self._info_at = time.monotonic()
        return self._info

    async def _async_fetch_core(self) -> tuple[
        dict[str, Any],
        list[dict[str, Any]],
        dict[str, list[dict[str, Any]]],
        dict[str, list[dict[str, Any]]],
        list[dict[str, Any]],
    ]:
        return await asyncio.gather(
            self._async_info(),
            self.client.async_get_rooms(),
            self.client.async_get_parent_devices(),
            self.client.async_get_devices(),
            self.client.async_get_custom_device_modules(),
        )

    async def _async_update_data(self) -> SinumHomeAssistantData:
        last_error: Exception | None = None
        info: dict[str, Any] = {}
        rooms: list[dict[str, Any]] = []
        parents: dict[str, list[dict[str, Any]]] = {}
        devices: dict[str, list[dict[str, Any]]] = {}
        modules: list[dict[str, Any]] = []
        for attempt in range(3):
            try:
                (
                    info,
                    rooms,
                    parents,
                    devices,
                    modules,
                ) = await self._async_fetch_core()
                last_error = None
                break
            except SinumAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except (SinumHomeAssistantError, TimeoutError, OSError) as err:
                last_error = err
                switched = False
                if self.transport is not None and self.transport.is_auto:
                    if self.transport.active == LOCAL:
                        switched = await self.transport.async_switch(
                            CLOUD, f"local error: {err}"
                        )
                    elif self.transport.active == CLOUD:
                        switched = await self.transport.async_recover_local()
                if switched:
                    _LOGGER.warning(
                        "Sinum transport failover after core error: %s", err
                    )
                    if attempt < 2:
                        continue
                if attempt < 2:
                    _LOGGER.debug(
                        "Sinum core request failed (attempt %s): %s",
                        attempt + 1,
                        err,
                    )
                    await asyncio.sleep(1.5 * (attempt + 1))
        if last_error is not None:
            raise UpdateFailed(str(last_error)) from last_error

        weather: dict[str, Any] | None = None
        if self.enable_weather:
            try:
                weather = await self.client.async_get_weather()
            except SinumNotSupportedError:
                weather = None
            except SinumAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except SinumHomeAssistantError as err:
                _LOGGER.debug("Sinum weather unavailable: %s", err)

        schedules: list[dict[str, Any]] = []
        if self.enable_schedules:
            try:
                schedules = await self.client.async_get_schedules()
            except SinumNotSupportedError:
                schedules = []
            except SinumAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except SinumHomeAssistantError as err:
                _LOGGER.debug("Sinum schedules unavailable: %s", err)
        scenes: list[dict[str, Any]] = []
        try:
            scenes = await self.client.async_get_scenes()
        except SinumNotSupportedError:
            scenes = []
        except SinumAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except SinumHomeAssistantError as err:
            _LOGGER.debug("Sinum scenes unavailable: %s", err)
        automations: list[dict[str, Any]] = []
        try:
            automations = await self.client.async_get_automations()
        except SinumNotSupportedError:
            automations = []
        except SinumAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except SinumHomeAssistantError as err:
            _LOGGER.debug("Sinum automations unavailable: %s", err)
        maintenance: dict[str, Any] = {}
        try:
            maintenance = await self.client.async_get_maintenance_status()
        except SinumAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except SinumHomeAssistantError as err:
            _LOGGER.debug("Sinum maintenance status unavailable: %s", err)
        energy_center = self._energy_center
        if (
            time.monotonic() - self._energy_at >= 60
            or not energy_center
        ):
            try:
                energy_center = await self.client.async_get_energy_center()
                self._energy_center = energy_center
                self._energy_at = time.monotonic()
            except SinumAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except SinumHomeAssistantError as err:
                _LOGGER.debug(
                    "Sinum energy center unavailable: %s", err
                )
        data = build_data(
            info=info,
            rooms=rooms,
            parents=parents,
            devices=devices,
            custom_modules=modules,
            weather=weather,
            schedules=schedules,
            scenes=scenes,
            automations=automations,
            maintenance=maintenance,
            energy_center=energy_center,
        )
        keys: set[tuple[str, int]] = set()
        for group, items in data.device_groups.items():
            keys.update((group, device_id) for device_id in items)
        for group, items in data.parent_groups.items():
            keys.update(
                (f"parent:{group}", parent_id) for parent_id in items
            )
        keys.update(("schedule", schedule_id) for schedule_id in data.schedules)
        keys.update(("scene", scene_id) for scene_id in data.scenes)
        keys.update(
            ("automation", automation_id)
            for automation_id in data.automations
        )
        keys.update(
            ("custom_module", module_id)
            for module_id in data.custom_modules
        )
        if self._known_keys is None:
            self._known_keys = keys
        elif keys != self._known_keys and not self._reload_requested:
            self._reload_requested = True
            _LOGGER.info(
                "Sinum device set changed; reloading config entry"
            )
            self.hass.async_create_task(
                self.hass.config_entries.async_reload(
                    self.config_entry.entry_id
                )
            )
        return data

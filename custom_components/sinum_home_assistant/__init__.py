"""Sinum Home Assistant integration for Home Assistant."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    SinumAuthError,
    SinumHomeAssistantClient,
    SinumHomeAssistantError,
    SinumLocalClient,
)
from .bridge import SinumBridge
from .const import (
    CONF_API_TOKEN,
    CONF_BRIDGE_ENABLED,
    CONF_CONNECTION_MODE,
    CONF_DEVICE_ID,
    CONF_EMAIL,
    CONF_HOST,
    CONF_REFRESH_TOKEN,
    CONNECTION_MODE_AUTO,
    CONNECTION_MODE_LOCAL,
    DEFAULT_CONNECTION_MODE,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import SinumHomeAssistantCoordinator
from .entity import (
    async_assign_areas,
    async_ensure_device_hierarchy,
    async_remove_deprecated_entities,
    async_remove_orphan_devices,
    async_remove_schedule_entities,
    async_remove_stale_relay_switches,
    async_remove_system_module_entities,
    async_remove_weather_entities,
)
from .local_stream import SinumLocalStream
from .services import async_setup_services, async_unload_services
from .transport import SinumTransportManager

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up the integration services."""

    await async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Sinum Home Assistant from a config entry."""

    async def _store_refresh_token(token: str) -> None:
        if entry.data.get(CONF_REFRESH_TOKEN) == token:
            return
        hass.config_entries.async_update_entry(
            entry,
            data={**entry.data, CONF_REFRESH_TOKEN: token},
        )

    mode = entry.data.get(CONF_CONNECTION_MODE, DEFAULT_CONNECTION_MODE)
    local_stream = None
    bridge = None
    transport: SinumTransportManager | None = None

    if mode == CONNECTION_MODE_AUTO:
        local_client = SinumLocalClient(
            async_get_clientsession(hass),
            host=str(entry.data.get(CONF_HOST, "")),
            token=str(entry.data.get(CONF_API_TOKEN, "")),
        )
        cloud_client = SinumHomeAssistantClient(
            async_get_clientsession(hass),
            email=entry.data[CONF_EMAIL],
            device_id=entry.data[CONF_DEVICE_ID],
            refresh_token=entry.data.get(CONF_REFRESH_TOKEN),
            token_update=_store_refresh_token,
        )
        active = "local"
        try:
            await local_client.async_ensure_token()
            await local_client.async_get_info()
        except (SinumAuthError, SinumHomeAssistantError):
            active = "cloud"
            await cloud_client.async_ensure_token()
        transport = SinumTransportManager(
            local_client, cloud_client, active
        )
        client: Any = transport
    elif mode == CONNECTION_MODE_LOCAL:
        client = SinumLocalClient(
            async_get_clientsession(hass),
            host=str(entry.data.get(CONF_HOST, "")),
            token=str(entry.data.get(CONF_API_TOKEN, "")),
        )
    else:
        client = SinumHomeAssistantClient(
            async_get_clientsession(hass),
            email=entry.data[CONF_EMAIL],
            device_id=entry.data[CONF_DEVICE_ID],
            refresh_token=entry.data.get(CONF_REFRESH_TOKEN),
            token_update=_store_refresh_token,
        )

    try:
        await client.async_ensure_token()
    except SinumAuthError as err:
        raise ConfigEntryAuthFailed(str(err)) from err
    except SinumHomeAssistantError as err:
        raise ConfigEntryNotReady(str(err)) from err

    coordinator = SinumHomeAssistantCoordinator(hass, entry, client)
    if transport is not None:
        coordinator.transport = transport
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    async def _async_start_local_stream() -> None:
        nonlocal local_stream
        if transport is not None:
            if transport.active != "local":
                return
            local_client = transport.local_client
        elif mode == CONNECTION_MODE_LOCAL:
            local_client = client
        else:
            return
        local_stream = SinumLocalStream(
            hass, local_client, coordinator
        )
        coordinator.local_stream = local_stream
        await local_stream.async_start()

    async def _async_stop_local_stream() -> None:
        nonlocal local_stream
        if local_stream is not None:
            await local_stream.async_stop()
            local_stream = None
            coordinator.local_stream = None

    async def _async_start_bridge() -> None:
        nonlocal bridge
        if not coordinator.options.get(CONF_BRIDGE_ENABLED, True):
            return
        bridge = SinumBridge(hass, entry, client)
        coordinator.bridge = bridge
        try:
            await bridge.async_start()
        except Exception:
            _LOGGER.exception("Cannot start Sinum bridge")
            await bridge.async_stop()
            bridge = None
            coordinator.bridge = None

    async def _async_stop_bridge() -> None:
        nonlocal bridge
        if bridge is not None:
            await bridge.async_stop()
            bridge = None
            coordinator.bridge = None

    async def _async_apply_transport(_target: str) -> None:
        await _async_stop_local_stream()
        await _async_stop_bridge()
        if transport is not None and transport.active == "local":
            await _async_start_local_stream()
        await _async_start_bridge()
        if bridge is not None:
            await bridge.async_sync_from_sinum()
        coordinator.async_set_updated_data(coordinator.data)

    if transport is not None:
        transport.bind_switch(_async_apply_transport)

    await _async_start_local_stream()

    async def _async_stop_runtime(_event: Event) -> None:
        if transport is not None:
            await transport.async_stop()
        await _async_stop_local_stream()
        await _async_stop_bridge()

    entry.async_on_unload(
        hass.bus.async_listen_once(
            EVENT_HOMEASSISTANT_STOP, _async_stop_runtime
        )
    )
    area_signature: set[tuple[str, str]] | None = None
    area_signature: set[tuple[str, str]] | None = None
    async_ensure_device_hierarchy(
        hass, entry, coordinator.data, coordinator.enable_system_modules
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    async_remove_stale_relay_switches(hass, entry, coordinator.data)
    if not coordinator.enable_system_modules:
        async_remove_system_module_entities(hass, entry)
    if not coordinator.enable_weather:
        async_remove_weather_entities(hass, entry)
    if not coordinator.enable_schedules:
        async_remove_schedule_entities(hass, entry)
    async_remove_deprecated_entities(
        hass,
        entry,
        coordinator.data,
        coordinator.enable_wtp_diagnostics,
    )
    async_remove_orphan_devices(hass, entry, coordinator.data)
    await async_assign_areas(hass, entry, coordinator.data)
    area_signature = set(coordinator.data.area_names.items())

    await _async_start_bridge()
    if bridge is not None:
        async def _async_stop_bridge_event(_event: Event) -> None:
            await _async_stop_bridge()

        entry.async_on_unload(
            hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_STOP, _async_stop_bridge_event
            )
        )
    if transport is not None:
        await transport.async_start_recovery()
        entry.async_on_unload(transport.async_stop)

    @callback
    def _handle_area_update() -> None:
        nonlocal area_signature
        signature = set(coordinator.data.area_names.items())
        if area_signature is not None and signature == area_signature:
            return
        area_signature = signature
        hass.async_create_task(
            async_assign_areas(hass, entry, coordinator.data)
        )

    entry.async_on_unload(coordinator.async_add_listener(_handle_area_update))
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Sinum Home Assistant config entry."""

    coordinator: SinumHomeAssistantCoordinator | None = entry.runtime_data
    transport = getattr(coordinator, "transport", None)
    if transport is not None:
        await transport.async_stop()
    local_stream = getattr(coordinator, "local_stream", None)
    if local_stream is not None:
        await local_stream.async_stop()
    bridge = getattr(coordinator, "bridge", None)
    if bridge is not None:
        await bridge.async_stop()
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        entry.runtime_data = None
        await async_unload_services(hass)
    return unloaded


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    coordinator: SinumHomeAssistantCoordinator | None = entry.runtime_data
    if coordinator is not None and dict(entry.options) != coordinator.options:
        await hass.config_entries.async_reload(entry.entry_id)

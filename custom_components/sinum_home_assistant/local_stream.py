"""Local Sinum WebSocket event stream."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SinumLocalClient
from .coordinator import SinumHomeAssistantCoordinator

_LOGGER = logging.getLogger(__name__)

RECONNECT_MIN = 2
RECONNECT_MAX = 60
REFRESH_DEBOUNCE = 0.5
REFRESH_EVENTS = {
    "device_state_changed",
    "device_list_changed",
    "scene_activated",
    "scene_completed",
    "scene_state_changed",
    "scene_added",
    "scene_removed",
    "automation_state_changed",
    "automation_added",
    "automation_removed",
}


class SinumLocalStream:
    """Listen to the local hub WebSocket and refresh on state changes."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: SinumLocalClient,
        coordinator: SinumHomeAssistantCoordinator,
    ) -> None:
        self._hass = hass
        self._client = client
        self._coordinator = coordinator
        self._task: asyncio.Task[Any] | None = None
        self._refresh_task: asyncio.Task[Any] | None = None
        self._stop = asyncio.Event()
        self.connected = False
        self.reconnects = 0
        self.last_event: str | None = None
        self.last_event_at: str | None = None
        self.last_error: str | None = None

    async def async_start(self) -> None:
        if self._task is not None:
            return
        self._stop.clear()
        self._task = self._hass.async_create_background_task(
            self._async_run(), "sinum local event stream"
        )

    async def async_stop(self) -> None:
        self._stop.set()
        if self._refresh_task is not None:
            self._refresh_task.cancel()
            self._refresh_task = None
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        self.connected = False

    def snapshot(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "reconnects": self.reconnects,
            "last_event": self.last_event,
            "last_event_at": self.last_event_at,
            "last_error": self.last_error,
        }

    async def _async_run(self) -> None:
        delay = RECONNECT_MIN
        while not self._stop.is_set():
            try:
                await self._async_listen()
                delay = RECONNECT_MIN
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001 - keep the stream alive
                self.last_error = str(err)
                _LOGGER.debug("Sinum local event stream error: %s", err)
            finally:
                self.connected = False
            if self._stop.is_set():
                break
            self.reconnects += 1
            try:
                await asyncio.wait_for(
                    self._stop.wait(), timeout=delay
                )
            except TimeoutError:
                delay = min(delay * 2, RECONNECT_MAX)

    async def _async_listen(self) -> None:
        session = async_get_clientsession(self._hass)
        async with session.ws_connect(
            self._client.websocket_url,
            heartbeat=30,
            timeout=30,
        ) as ws:
            self.connected = True
            self.last_error = None
            _LOGGER.info("Sinum local event stream connected")
            await self._coordinator.async_refresh()
            async for message in ws:
                if message.type == aiohttp.WSMsgType.TEXT:
                    self._handle(message.data)
                elif message.type in (
                    aiohttp.WSMsgType.CLOSED,
                    aiohttp.WSMsgType.CLOSE,
                    aiohttp.WSMsgType.ERROR,
                ):
                    break

    def _handle(self, raw: Any) -> None:
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError):
            return
        events = payload if isinstance(payload, list) else [payload]
        refresh = False
        bridge_relevant = False
        for event in events:
            if not isinstance(event, dict):
                continue
            data = event.get("data")
            if isinstance(data, dict):
                event_type = data.get("type")
                event_payload = data.get("payload")
            else:
                event_type = event.get("type")
                event_payload = event.get("payload")
            if event_type in REFRESH_EVENTS:
                refresh = True
                self.last_event = str(event_type)
                self.last_event_at = datetime.now(UTC).isoformat(
                    timespec="seconds"
                )
            if event_type == "custom_device_element_state_changed":
                bridge_relevant = True
            elif event_type == "custom_device_element_stateless_event":
                bridge_relevant = True
            elif (
                event_type == "device_state_changed"
                and isinstance(event_payload, dict)
                and event_payload.get("class")
                in ("custom_device_module", "virtual")
            ):
                bridge_relevant = True
        if refresh:
            self._schedule_refresh()
        if bridge_relevant:
            bridge = getattr(self._coordinator, "bridge", None)
            if bridge is not None:
                self._hass.async_create_task(
                    bridge.async_handle_sinum_event(event)
                )
                bridge.async_schedule_reconcile()

    def _schedule_refresh(self) -> None:
        if self._refresh_task is not None and not self._refresh_task.done():
            return
        self._refresh_task = self._hass.async_create_task(
            self._async_refresh_later()
        )

    async def _async_refresh_later(self) -> None:
        try:
            await asyncio.sleep(REFRESH_DEBOUNCE)
            await self._coordinator.async_refresh()
        except asyncio.CancelledError:
            raise
        except Exception as err:  # noqa: BLE001 - diagnostics only
            _LOGGER.debug("Sinum local refresh failed: %s", err)

"""Automatic local/cloud transport failover for Sinum."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from .api import SinumHomeAssistantError

_LOGGER = logging.getLogger(__name__)

LOCAL = "local"
CLOUD = "cloud"
RECOVERY_INTERVAL = 30


class SinumTransportManager:
    """Delegate to the active client and switch local <-> cloud on failures."""

    def __init__(
        self,
        local_client: Any,
        cloud_client: Any,
        active: str,
        on_switch: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        self.local_client = local_client
        self.cloud_client = cloud_client
        self._active = active
        self._on_switch = on_switch
        self._stop = asyncio.Event()
        self._recovery_task: asyncio.Task[Any] | None = None
        self.last_switch_reason: str | None = None

    @property
    def active(self) -> str:
        return self._active

    @property
    def client(self) -> Any:
        return (
            self.local_client if self._active == LOCAL else self.cloud_client
        )

    @property
    def is_auto(self) -> bool:
        return True

    @property
    def supports_stream(self) -> bool:
        return bool(getattr(self.client, "supports_stream", False))

    def bind_switch(
        self, callback: Callable[[str], Awaitable[None]]
    ) -> None:
        self._on_switch = callback

    async def async_switch(self, target: str, reason: str = "") -> bool:
        if target not in (LOCAL, CLOUD) or target == self._active:
            return False
        old = self._active
        self._active = target
        self.last_switch_reason = reason or None
        _LOGGER.info(
            "Sinum transport switched %s -> %s (%s)", old, target, reason
        )
        if self._on_switch is not None:
            await self._on_switch(target)
        return True

    async def async_probe_local(self) -> bool:
        try:
            await self.local_client.async_get_info()
        except (SinumHomeAssistantError, TimeoutError, OSError):
            return False
        return True

    async def async_recover_local(self) -> bool:
        if self._active != CLOUD:
            return False
        if not await self.async_probe_local():
            return False
        return await self.async_switch(LOCAL, "local recovered")

    async def async_start_recovery(self) -> None:
        if self._recovery_task is not None:
            return
        self._stop.clear()
        self._recovery_task = asyncio.create_task(self._recovery_loop())

    async def async_stop(self) -> None:
        self._stop.set()
        if self._recovery_task is not None:
            self._recovery_task.cancel()
            try:
                await self._recovery_task
            except asyncio.CancelledError:
                pass
            self._recovery_task = None

    async def _recovery_loop(self) -> None:
        while not self._stop.is_set():
            try:
                await asyncio.wait_for(
                    self._stop.wait(), timeout=RECOVERY_INTERVAL
                )
                break
            except TimeoutError:
                pass
            if self._active != CLOUD:
                continue
            try:
                await self.async_recover_local()
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001 - keep recovery alive
                _LOGGER.debug("Sinum local recovery probe failed: %s", err)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.client, name)

"""Tests for the automatic local/cloud transport manager."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "custom_components.sinum_home_assistant"
PACKAGE_DIR = ROOT / "custom_components" / "sinum_home_assistant"

components = types.ModuleType("custom_components")
components.__path__ = [str(ROOT / "custom_components")]
sys.modules.setdefault("custom_components", components)
package = types.ModuleType(PACKAGE)
package.__path__ = [str(PACKAGE_DIR)]
sys.modules.setdefault(PACKAGE, package)


def _load(name):
    full = f"{PACKAGE}.{name}"
    if full in sys.modules:
        return sys.modules[full]
    spec = importlib.util.spec_from_file_location(full, PACKAGE_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[full] = module
    spec.loader.exec_module(module)
    return module


_load("api")
transport = _load("transport")
SinumTransportManager = transport.SinumTransportManager


class FakeClient:
    supports_stream = False

    def __init__(self, *, info_ok=True):
        self.info_ok = info_ok
        self.info_calls = 0

    async def async_get_info(self):
        self.info_calls += 1
        if not self.info_ok:
            raise transport.SinumHomeAssistantError("offline")
        return {"uid": "test"}


@pytest.mark.asyncio
async def test_transport_switch_and_callback():
    local = FakeClient()
    cloud = FakeClient()
    seen = []

    async def callback(target):
        seen.append(target)

    manager = SinumTransportManager(local, cloud, "local", callback)

    assert manager.active == "local"
    assert manager.supports_stream is False
    assert await manager.async_switch("cloud", "test") is True
    assert manager.active == "cloud"
    assert seen == ["cloud"]
    assert manager.supports_stream is False


@pytest.mark.asyncio
async def test_transport_recovers_local_when_reachable():
    local = FakeClient()
    cloud = FakeClient()
    seen = []

    async def callback(target):
        seen.append(target)

    manager = SinumTransportManager(local, cloud, "cloud", callback)

    assert await manager.async_recover_local() is True
    assert manager.active == "local"
    assert seen == ["local"]


@pytest.mark.asyncio
async def test_transport_keeps_cloud_while_local_down():
    local = FakeClient(info_ok=False)
    cloud = FakeClient()
    manager = SinumTransportManager(local, cloud, "cloud")

    assert await manager.async_recover_local() is False
    assert manager.active == "cloud"

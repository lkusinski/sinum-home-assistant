"""Tests for pure bridge helpers."""

from __future__ import annotations

import importlib.util
import sys
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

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


utils = _load("bridge_utils")


def test_clamp_heat_pump_target_uses_module_range():
    assert utils.clamp_heat_pump_target(320, 0, 1000) == 320
    assert utils.clamp_heat_pump_target(1200, 0, 1000) == 1000
    assert utils.clamp_heat_pump_target(-20, 0, 1000) == 0
    assert utils.clamp_heat_pump_target(None, 0, 1000) is None
    assert utils.clamp_heat_pump_target(320, 500, 400) == 500


def test_error_is_recent_with_timezone():
    now = datetime(2026, 12, 3, 8, 0, tzinfo=UTC)
    assert utils.error_is_recent(
        (now - timedelta(seconds=30)).isoformat(), now
    )
    assert not utils.error_is_recent(
        (now - timedelta(seconds=600)).isoformat(), now
    )
    assert not utils.error_is_recent(None, now)
    assert not utils.error_is_recent("not-a-date", now)

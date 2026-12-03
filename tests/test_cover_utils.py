"""Tests for HA cover <-> Sinum cover helpers."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from types import SimpleNamespace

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


cover = _load("cover_utils")


def state(value, **attributes):
    return SimpleNamespace(state=value, attributes=attributes)


def test_ha_cover_position_uses_attribute():
    assert cover.ha_cover_position(state("open", current_position=42.4)) == 42
    assert cover.ha_cover_position(state("closed", current_position=0)) == 0


def test_ha_cover_position_falls_back_to_state():
    assert cover.ha_cover_position(state("open")) == 100
    assert cover.ha_cover_position(state("closed")) == 0
    assert cover.ha_cover_position(state("unavailable")) is None


def test_ha_cover_desired_normalizes_bounds():
    assert cover.ha_cover_desired(state("open", current_position=130)) == {
        "position": 100
    }
    assert cover.ha_cover_desired(state("closed", current_position=-5)) == {
        "position": 0
    }
    assert cover.ha_cover_desired(state("unavailable")) == {}


def test_sinum_blind_values_clamps_and_reads_tilt():
    values = cover.sinum_blind_values(
        {"target_opening": 120, "current_opening": -5, "target_tilt": 30}
    )
    assert values == {
        "position": 100,
        "current_position": 0,
        "tilt": 30,
    }


def test_blind_ha_position_prefers_current_then_target():
    assert cover.blind_ha_position(
        {"position": 80, "current_position": 42}
    ) == 42
    assert cover.blind_ha_position({"position": 80}) == 80
    assert cover.blind_ha_position({"position": 130}) == 100
    assert cover.blind_ha_position({}) is None


def test_sinum_gate_values_and_position():
    assert cover.sinum_gate_values({"state": "open"}) == {"state": "open"}
    assert cover.sinum_gate_values({"state": "bogus"}) == {"state": "no_move"}
    assert cover.gate_position("opening") == 100
    assert cover.gate_position("closing") == 0
    assert cover.gate_position("no_move") is None


def test_gate_command_from_ha_state():
    assert cover.gate_command(state("open")) == "full_open"
    assert cover.gate_command(state("opening")) == "full_open"
    assert cover.gate_command(state("closed")) == "close"
    assert cover.gate_command(state("unavailable")) is None


def test_blind_lua_creates_module_and_mirrors_position():
    lua = cover.BLIND_DEVICE_LUA
    assert 'type="blind_controller"' in lua
    assert "current_opening = value" in lua

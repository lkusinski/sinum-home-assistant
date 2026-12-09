"""Tests for camera helpers."""

from __future__ import annotations

import base64
import importlib.util
import sys
import types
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

spec = importlib.util.spec_from_file_location(
    f"{PACKAGE}.camera_utils", PACKAGE_DIR / "camera_utils.py"
)
camera_utils = importlib.util.module_from_spec(spec)
sys.modules[f"{PACKAGE}.camera_utils"] = camera_utils
spec.loader.exec_module(camera_utils)

video_stream_source = camera_utils.video_stream_source
decode_snapshot = camera_utils.decode_snapshot


def test_stream_source_from_path():
    device = {"ip": "192.168.1.104", "port": 8554, "url": "/kamera_230_sub"}
    assert (
        video_stream_source(device)
        == "rtsp://192.168.1.104:8554/kamera_230_sub"
    )


def test_stream_source_keeps_absolute_url():
    device = {"ip": "192.168.1.104", "url": "rtsp://cam/live"}
    assert video_stream_source(device) == "rtsp://cam/live"


def test_stream_source_defaults_port():
    device = {"ip": "10.0.0.5", "url": "stream0"}
    assert video_stream_source(device) == "rtsp://10.0.0.5:554/stream0"


def test_stream_source_missing_fields():
    assert video_stream_source({}) is None
    assert video_stream_source({"url": "/stream"}) is None


def test_decode_snapshot():
    payload = base64.b64encode(b"\xff\xd8test").decode()
    assert decode_snapshot(payload) == b"\xff\xd8test"
    assert decode_snapshot(None) is None
    assert decode_snapshot("") is None
    assert decode_snapshot("not base64 !!!") is None

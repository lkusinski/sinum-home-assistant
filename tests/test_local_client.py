"""Tests for the local Sinum API client."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "custom_components.sinum_home_assistant"

components = types.ModuleType("custom_components")
components.__path__ = [str(ROOT / "custom_components")]
sys.modules.setdefault("custom_components", components)
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "custom_components" / "sinum_home_assistant")]
sys.modules.setdefault(PACKAGE, package)

spec = importlib.util.spec_from_file_location(
    f"{PACKAGE}.api", ROOT / "custom_components" / "sinum_home_assistant" / "api.py"
)
api = importlib.util.module_from_spec(spec)
sys.modules[f"{PACKAGE}.api"] = api
spec.loader.exec_module(api)

SinumAuthError = api.SinumAuthError
SinumLocalClient = api.SinumLocalClient
SinumNotSupportedError = api.SinumNotSupportedError
normalize_local_host = api.normalize_local_host


class FakeResponse:
    def __init__(self, status, body=""):
        self.status = status
        self._body = body

    async def text(self):
        return self._body


class FakeRequest:
    def __init__(self, response):
        self._response = response

    async def __aenter__(self):
        return self._response

    async def __aexit__(self, *_exc):
        return False


class FakeSession:
    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        status, body = self.responses.pop(0)
        return FakeRequest(FakeResponse(status, body))


def make_client(session, token="secret"):
    return SinumLocalClient(session, host="192.168.1.241", token=token)


def test_normalize_local_host():
    assert normalize_local_host("192.168.1.241") == "192.168.1.241"
    assert normalize_local_host("http://192.168.1.241/") == "192.168.1.241"
    assert normalize_local_host("https://hub.local:8123/path") == "hub.local:8123"
    assert normalize_local_host("") == ""


def test_local_client_is_not_streaming():
    assert SinumLocalClient.supports_stream is False


@pytest.mark.asyncio
async def test_local_request_url_and_header():
    session = FakeSession([(200, '{"data": {"name": "sinum"}}')])
    client = make_client(session)

    result = await client.async_get_info()

    assert result == {"name": "sinum"}
    method, url, kwargs = session.calls[0]
    assert method == "GET"
    assert url == "http://192.168.1.241/api/v1/info"
    assert kwargs["headers"]["Authorization"] == "secret"
    assert "X-Device-ID" not in kwargs["headers"]


@pytest.mark.asyncio
async def test_local_patch_device_builds_path():
    session = FakeSession([(200, "{}")])
    client = make_client(session)

    await client.async_patch_device("wtp", 8, {"open": True})

    method, url, kwargs = session.calls[0]
    assert method == "PATCH"
    assert url == "http://192.168.1.241/api/v1/devices/wtp/8"
    assert kwargs["json"] == {"open": True}


@pytest.mark.asyncio
async def test_local_401_raises_auth_error():
    session = FakeSession([(401, "Unauthorized")])
    client = make_client(session)

    with pytest.raises(SinumAuthError):
        await client.async_get("rooms")


@pytest.mark.asyncio
async def test_local_404_raises_not_supported():
    session = FakeSession([(404, "missing")])
    client = make_client(session)

    with pytest.raises(SinumNotSupportedError):
        await client.async_get("maintenance-manager/status")


@pytest.mark.asyncio
async def test_local_missing_token_fails():
    session = FakeSession([])
    client = make_client(session, token="")

    with pytest.raises(SinumAuthError):
        await client.async_get("rooms")


@pytest.mark.asyncio
async def test_local_maintenance_missing_returns_empty():
    session = FakeSession([(404, "missing")])
    client = make_client(session)

    assert await client.async_get_maintenance_status() == {}


def test_websocket_url_uses_token():
    session = FakeSession([])
    client = SinumLocalClient(
        session, host="http://192.168.1.241", token="secret"
    )
    assert (
        client.websocket_url
        == "ws://192.168.1.241/api/v1/ws?access_token=secret"
    )


def test_websocket_url_https():
    session = FakeSession([])
    client = SinumLocalClient(
        session, host="https://hub.local:8443", token="t"
    )
    assert (
        client.websocket_url
        == "wss://hub.local:8443/api/v1/ws?access_token=t"
    )


@pytest.mark.asyncio
async def test_local_login_returns_session_without_token_header():
    session = FakeSession([(200, '{"data": {"session": "sess"}}')])
    client = make_client(session, token="")

    assert await client.async_login("user", "pass") == "sess"

    method, url, kwargs = session.calls[0]
    assert method == "POST"
    assert url == "http://192.168.1.241/api/v1/login"
    assert kwargs["json"] == {"username": "user", "password": "pass"}
    assert "Authorization" not in kwargs["headers"]


@pytest.mark.asyncio
async def test_local_create_api_token_uses_session():
    session = FakeSession([(200, '{"data": {"id": 7, "token": "tok"}}')])
    client = make_client(session, token="")

    data = await client.async_create_api_token("sess", "Home Assistant")

    assert data["token"] == "tok"
    method, url, kwargs = session.calls[0]
    assert method == "POST"
    assert url == "http://192.168.1.241/api/v1/settings/api-token"
    assert kwargs["json"] == {"name": "Home Assistant"}
    assert kwargs["headers"]["Authorization"] == "sess"


@pytest.mark.asyncio
async def test_local_delete_api_token_uses_session():
    session = FakeSession([(204, "")])
    client = make_client(session, token="")

    await client.async_delete_api_token("sess", 7)

    method, url, kwargs = session.calls[0]
    assert method == "DELETE"
    assert url == "http://192.168.1.241/api/v1/settings/api-token/7"
    assert kwargs["headers"]["Authorization"] == "sess"

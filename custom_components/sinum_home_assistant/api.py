"""Small async client for the Sinum cloud proxy API."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import urlsplit

import aiohttp

from .const import (
    API_BASE,
    APP_BASIC,
    MAINTENANCE_URL,
    OAUTH_URL,
    TOKEN_SAFETY,
)

REQUEST_RETRIES = 2
REQUEST_RETRY_DELAY = 0.75


class SinumHomeAssistantError(Exception):
    """Base error for the Sinum cloud client."""


class SinumAuthError(SinumHomeAssistantError):
    """Authentication or token refresh failed."""


class SinumConnectionError(SinumHomeAssistantError):
    """The cloud could not be reached."""


class SinumApiError(SinumHomeAssistantError):
    """The cloud returned an unexpected response."""


class SinumNotSupportedError(SinumHomeAssistantError):
    """The cloud does not expose this endpoint."""


def normalize_local_host(host: str) -> str:
    """Return a bare host[:port] from a user supplied host or URL."""

    value = str(host or "").strip().rstrip("/")
    if not value:
        return ""
    if "://" in value:
        parsed = urlsplit(value)
        return parsed.netloc or parsed.path
    return value


class _SinumClientCommon:
    """Endpoints shared by the cloud proxy and the local API."""

    supports_stream = True
    maintenance_url = MAINTENANCE_URL

    async def async_get(self, path: str) -> Any:
        raise NotImplementedError

    async def async_patch(self, path: str, payload: dict[str, Any]) -> Any:
        raise NotImplementedError

    async def async_post(self, path: str, payload: dict[str, Any]) -> Any:
        raise NotImplementedError

    async def async_delete(self, path: str) -> Any:
        raise NotImplementedError

    async def async_get_info(self) -> dict[str, Any]:
        data = await self.async_get("info")
        return data.get("data", {}) if isinstance(data, dict) else {}

    async def async_get_rooms(self) -> list[dict[str, Any]]:
        data = await self.async_get("rooms")
        value = data.get("data", []) if isinstance(data, dict) else []
        return value if isinstance(value, list) else []

    async def async_get_devices(self) -> dict[str, list[dict[str, Any]]]:
        data = await self.async_get("devices")
        value = data.get("data", {}) if isinstance(data, dict) else {}
        return value if isinstance(value, dict) else {}

    async def async_get_parent_devices(self) -> dict[str, list[dict[str, Any]]]:
        data = await self.async_get("parent-devices")
        value = data.get("data", {}) if isinstance(data, dict) else {}
        return value if isinstance(value, dict) else {}

    async def async_get_weather(self) -> dict[str, Any]:
        data = await self.async_get("weather")
        return data.get("data", {}) if isinstance(data, dict) else {}

    async def async_get_energy_center(self) -> dict[str, Any]:
        paths = {
            "flow": "energy-center/flow-monitor",
            "consumption": "energy-center/energy-consumption",
            "production": "energy-center/energy-production",
            "storage": "energy-center/energy-storage",
            "prices": "energy-center/prices",
            "associations": "energy-center/associations",
        }
        result: dict[str, Any] = {}
        for key, path in paths.items():
            try:
                data = await self.async_get(path)
            except SinumNotSupportedError:
                result[key] = None
                continue
            except SinumHomeAssistantError:
                result[key] = None
                continue
            result[key] = (
                data.get("data") if isinstance(data, dict) else None
            )
        return result

    async def async_get_maintenance_status(self) -> dict[str, Any]:
        try:
            data = await self._async_request("GET", self.maintenance_url)
        except SinumNotSupportedError:
            return {}
        return data if isinstance(data, dict) else {}

    async def async_get_custom_device_modules(
        self,
    ) -> list[dict[str, Any]]:
        try:
            data = await self.async_get("devices/custom-device-module")
        except SinumNotSupportedError:
            return []
        value = data.get("data", []) if isinstance(data, dict) else []
        return value if isinstance(value, list) else []

    async def async_get_schedules(self) -> list[dict[str, Any]]:
        data = await self.async_get("schedules")
        value = data.get("data", []) if isinstance(data, dict) else []
        return value if isinstance(value, list) else []

    async def async_get_scenes(self) -> list[dict[str, Any]]:
        data = await self.async_get("scenes")
        value = data.get("data", []) if isinstance(data, dict) else []
        return value if isinstance(value, list) else []

    async def async_get_automations(self) -> list[dict[str, Any]]:
        data = await self.async_get("automations")
        value = data.get("data", []) if isinstance(data, dict) else []
        return value if isinstance(value, list) else []

    async def async_patch_device(
        self, device_class: str, device_id: int, payload: dict[str, Any]
    ) -> Any:
        return await self.async_patch(
            f"devices/{device_class}/{device_id}", payload
        )


class SinumHomeAssistantClient(_SinumClientCommon):
    """Cloud API client with password and refresh-token support."""

    supports_stream = True
    maintenance_url = MAINTENANCE_URL

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        email: str,
        device_id: str,
        password: str | None = None,
        refresh_token: str | None = None,
        token_update: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        self._session = session
        self._email = email
        self._device_id = device_id
        self._password = password
        self._refresh_token = refresh_token
        self._token_update = token_update
        self._access_token: str | None = None
        self._expires_at = 0.0
        self._lock = asyncio.Lock()
        self._request_lock = asyncio.Lock()

    @property
    def device_id(self) -> str:
        return self._device_id

    @property
    def refresh_token(self) -> str | None:
        return self._refresh_token

    async def _post_token(self, fields: dict[str, str]) -> None:
        try:
            async with self._session.post(
                OAUTH_URL,
                data=fields,
                headers={
                    "Authorization": "Basic " + APP_BASIC,
                    "Accept": "application/json",
                },
                timeout=aiohttp.ClientTimeout(total=30),
            ) as response:
                body = await response.text()
                if response.status != 200:
                    raise SinumAuthError(
                        f"Sinum OAuth failed with HTTP {response.status}"
                    )
                data = json.loads(body)
        except SinumAuthError:
            raise
        except (aiohttp.ClientError, TimeoutError, json.JSONDecodeError) as err:
            raise SinumConnectionError(f"Sinum OAuth request failed: {err}") from err

        access_token = data.get("access_token")
        if not access_token:
            raise SinumAuthError("Sinum OAuth response has no access token")

        self._access_token = str(access_token)
        self._expires_at = (
            time.monotonic() + int(data.get("expires_in", 599)) - TOKEN_SAFETY
        )

        refresh_token = data.get("refresh_token")
        if refresh_token and refresh_token != self._refresh_token:
            self._refresh_token = str(refresh_token)
            if self._token_update is not None:
                await self._token_update(self._refresh_token)

    async def async_login(self) -> None:
        if not self._password:
            raise SinumAuthError("No password available")
        await self._post_token(
            {
                "grant_type": "password",
                "username": self._email,
                "password": self._password,
                "device_info": "Home Assistant / Sinum Home Assistant",
                "os_info": "Linux",
            }
        )

    async def _async_refresh(self) -> None:
        if not self._refresh_token:
            raise SinumAuthError("No refresh token available")
        await self._post_token(
            {
                "grant_type": "refresh_token",
                "refresh_token": self._refresh_token,
            }
        )

    async def async_ensure_token(self, force: bool = False) -> str:
        async with self._lock:
            if (
                not force
                and self._access_token
                and time.monotonic() < self._expires_at
            ):
                return self._access_token

            if self._refresh_token:
                try:
                    await self._async_refresh()
                    return self._access_token  # type: ignore[return-value]
                except SinumAuthError:
                    if not self._password:
                        raise
                except SinumConnectionError:
                    raise

            await self.async_login()
            return self._access_token  # type: ignore[return-value]

    async def _async_request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        retry: bool = True,
    ) -> Any:
        # The Sinum cloud allows only one request in flight per device id.
        # Coordinator polls, the bridge and entity actions all share this
        # client, so serialize requests instead of racing into HTTP 429.
        url = path if path.startswith("http") else f"{API_BASE}/{path.lstrip('/')}"
        attempts = REQUEST_RETRIES + 1 if retry else 1
        token = await self.async_ensure_token()
        async with self._request_lock:
            last_error: SinumHomeAssistantError | None = None
            for attempt in range(attempts):
                headers = {
                    "Authorization": f"Bearer {token}",
                    "X-Device-ID": self._device_id,
                    "Accept": "application/json",
                }
                try:
                    async with self._session.request(
                        method,
                        url,
                        headers=headers,
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=45),
                    ) as response:
                        if response.status == 401:
                            if attempt < attempts - 1:
                                token = await self.async_ensure_token(
                                    force=True
                                )
                                continue
                            raise SinumAuthError(
                                f"{method} {path} failed with HTTP 401"
                            )
                        if response.status == 429:
                            body = (await response.text())[:120]
                            last_error = SinumApiError(
                                f"{method} {path} failed with HTTP 429: {body}"
                            )
                            if attempt < attempts - 1:
                                await asyncio.sleep(
                                    REQUEST_RETRY_DELAY * (2**attempt)
                                )
                                continue
                            raise last_error
                        if response.status in (500, 502, 503, 504):
                            body = (await response.text())[:120]
                            last_error = SinumApiError(
                                f"{method} {path} failed with HTTP "
                                f"{response.status}: {body}"
                            )
                            if attempt < attempts - 1:
                                await asyncio.sleep(
                                    REQUEST_RETRY_DELAY * (2**attempt)
                                )
                                continue
                            raise last_error
                        if response.status in (404, 501):
                            raise SinumNotSupportedError(path)
                        if response.status == 304:
                            return None
                        if response.status >= 400:
                            body = (await response.text())[:200]
                            raise SinumApiError(
                                f"{method} {path} failed with HTTP "
                                f"{response.status}: {body}"
                            )
                        if response.status == 204:
                            return None
                        body = await response.text()
                        if not body:
                            return None
                        return json.loads(body)
                except SinumHomeAssistantError:
                    raise
                except (
                    aiohttp.ClientError,
                    TimeoutError,
                    json.JSONDecodeError,
                ) as err:
                    raise SinumConnectionError(
                        f"{method} {path} failed: {err}"
                    ) from err
            if last_error is not None:
                raise last_error
        return None

    async def async_get(self, path: str) -> Any:
        return await self._async_request("GET", path)

    async def async_patch(self, path: str, payload: dict[str, Any]) -> Any:
        return await self._async_request("PATCH", path, payload=payload)

    async def async_post(self, path: str, payload: dict[str, Any]) -> Any:
        return await self._async_request("POST", path, payload=payload)

    async def async_delete(self, path: str) -> Any:
        return await self._async_request("DELETE", path)


class SinumLocalClient(_SinumClientCommon):
    """Local Sinum API client using a static integration token."""

    supports_stream = False
    maintenance_url = "maintenance-manager/status"

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        host: str,
        token: str,
    ) -> None:
        self._session = session
        raw_host = str(host or "").strip()
        self._host = normalize_local_host(raw_host)
        self._scheme = (
            "https" if raw_host.lower().startswith("https://") else "http"
        )
        self._token = str(token or "").strip()
        self._request_lock = asyncio.Lock()
        self._base = f"{self._scheme}://{self._host}/api/v1"

    @property
    def host(self) -> str:
        return self._host

    @property
    def scheme(self) -> str:
        return self._scheme

    @property
    def websocket_url(self) -> str:
        scheme = "wss" if self._scheme == "https" else "ws"
        return (
            f"{scheme}://{self._host}/api/v1/ws"
            f"?access_token={self._token}"
        )

    @property
    def device_id(self) -> str:
        return self._host

    @property
    def refresh_token(self) -> None:
        return None

    @property
    def is_local(self) -> bool:
        return True

    async def async_ensure_token(self) -> str:
        if not self._token:
            raise SinumAuthError("No local API token configured")
        return self._token

    async def _async_request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        retry: bool = True,
        auth_token: str | None = None,
    ) -> Any:
        url = (
            path
            if path.startswith("http")
            else f"{self._base}/{path.lstrip('/')}"
        )
        attempts = REQUEST_RETRIES + 1 if retry else 1
        token = (
            await self.async_ensure_token()
            if auth_token is None
            else auth_token
        )
        async with self._request_lock:
            last_error: SinumHomeAssistantError | None = None
            for attempt in range(attempts):
                headers = {"Accept": "application/json"}
                if token:
                    headers["Authorization"] = token
                try:
                    async with self._session.request(
                        method,
                        url,
                        headers=headers,
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=45),
                    ) as response:
                        if response.status == 401:
                            raise SinumAuthError(
                                f"{method} {path} failed with HTTP 401"
                            )
                        if response.status == 429:
                            body = (await response.text())[:120]
                            last_error = SinumApiError(
                                f"{method} {path} failed with HTTP 429: "
                                f"{body}"
                            )
                            if attempt < attempts - 1:
                                await asyncio.sleep(
                                    REQUEST_RETRY_DELAY * (2**attempt)
                                )
                                continue
                            raise last_error
                        if response.status in (500, 502, 503, 504):
                            body = (await response.text())[:120]
                            last_error = SinumApiError(
                                f"{method} {path} failed with HTTP "
                                f"{response.status}: {body}"
                            )
                            if attempt < attempts - 1:
                                await asyncio.sleep(
                                    REQUEST_RETRY_DELAY * (2**attempt)
                                )
                                continue
                            raise last_error
                        if response.status in (404, 501):
                            raise SinumNotSupportedError(path)
                        if response.status == 304:
                            return None
                        if response.status >= 400:
                            body = (await response.text())[:200]
                            raise SinumApiError(
                                f"{method} {path} failed with HTTP "
                                f"{response.status}: {body}"
                            )
                        if response.status == 204:
                            return None
                        body = await response.text()
                        if not body:
                            return None
                        return json.loads(body)
                except SinumHomeAssistantError:
                    raise
                except (
                    aiohttp.ClientError,
                    TimeoutError,
                    json.JSONDecodeError,
                ) as err:
                    raise SinumConnectionError(
                        f"{method} {path} failed: {err}"
                    ) from err
            if last_error is not None:
                raise last_error
        return None

    async def async_login(self, username: str, password: str) -> str:
        """Log in with a local hub account and return the session token."""
        data = await self._async_request(
            "POST",
            "login",
            payload={"username": username, "password": password},
            auth_token="",
        )
        if not isinstance(data, dict):
            raise SinumAuthError("Local login returned no session")
        payload = data.get("data", data)
        session = payload.get("session") if isinstance(payload, dict) else None
        if not session:
            raise SinumAuthError("Local login returned no session")
        return str(session)

    async def async_create_api_token(
        self, session_token: str, name: str
    ) -> dict[str, Any]:
        """Create a static integration token using a local user session."""
        data = await self._async_request(
            "POST",
            "settings/api-token",
            payload={"name": name},
            auth_token=session_token,
        )
        payload = data.get("data", data) if isinstance(data, dict) else None
        if not isinstance(payload, dict) or not payload.get("token"):
            raise SinumApiError("Local API token creation failed")
        return payload

    async def async_delete_api_token(
        self, session_token: str, token_id: int | str
    ) -> None:
        """Delete an integration token created during onboarding."""
        await self._async_request(
            "DELETE",
            f"settings/api-token/{token_id}",
            auth_token=session_token,
        )

    async def async_get(self, path: str) -> Any:
        return await self._async_request("GET", path)

    async def async_patch(self, path: str, payload: dict[str, Any]) -> Any:
        return await self._async_request("PATCH", path, payload=payload)

    async def async_post(self, path: str, payload: dict[str, Any]) -> Any:
        return await self._async_request("POST", path, payload=payload)

    async def async_delete(self, path: str) -> Any:
        return await self._async_request("DELETE", path)

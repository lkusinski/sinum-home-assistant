"""Config flow for Sinum Home Assistant."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.data_entry_flow import AbortFlow
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    SinumApiError,
    SinumAuthError,
    SinumHomeAssistantClient,
    SinumHomeAssistantError,
    SinumLocalClient,
    normalize_local_host,
)
from .const import (
    CONF_API_TOKEN,
    CONF_BRIDGE_ENABLED,
    CONF_BRIDGE_LABEL,
    CONF_BRIDGE_ROOM_ID,
    CONF_CONNECTION_MODE,
    CONF_DEVICE_ID,
    CONF_EMAIL,
    CONF_ENABLE_SCHEDULES,
    CONF_ENABLE_SYSTEM_MODULES,
    CONF_ENABLE_WEATHER,
    CONF_ENABLE_WTP_DIAGNOSTICS,
    CONF_HOST,
    CONF_HUB_NAME,
    CONF_PASSWORD,
    CONF_REFRESH_TOKEN,
    CONF_SCAN_INTERVAL,
    CONNECTION_MODE_AUTO,
    CONNECTION_MODE_CLOUD,
    CONNECTION_MODE_LOCAL,
    CONNECTION_MODE_LOCAL_LOGIN,
    DEFAULT_BRIDGE_LABEL,
    DEFAULT_CONNECTION_MODE,
    DEFAULT_ONBOARDING_MODE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

DEVICE_ID_EXAMPLE = "0x1234abcd0000000000000000000000"


def _mode_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_CONNECTION_MODE, default=DEFAULT_ONBOARDING_MODE
            ): SelectSelector(
                SelectSelectorConfig(
                    options=[
                        CONNECTION_MODE_LOCAL_LOGIN,
                        CONNECTION_MODE_LOCAL,
                        CONNECTION_MODE_AUTO,
                        CONNECTION_MODE_CLOUD,
                    ]
                )
            ),
        }
    )


def _user_schema(
    email: str | None = None, device_id: str | None = None
) -> vol.Schema:
    email_field = (
        vol.Required(CONF_EMAIL, default=email)
        if email
        else vol.Required(CONF_EMAIL)
    )
    device_field = (
        vol.Required(CONF_DEVICE_ID, default=device_id)
        if device_id
        else vol.Required(CONF_DEVICE_ID)
    )
    return vol.Schema(
        {
            email_field: TextSelector(
                TextSelectorConfig(type=TextSelectorType.EMAIL)
            ),
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
            device_field: TextSelector(
                TextSelectorConfig(type=TextSelectorType.TEXT)
            ),
        }
    )


def _local_schema(host: str | None = None) -> vol.Schema:
    host_field = (
        vol.Required(CONF_HOST, default=host)
        if host
        else vol.Required(CONF_HOST)
    )
    return vol.Schema(
        {
            host_field: TextSelector(
                TextSelectorConfig(type=TextSelectorType.TEXT)
            ),
            vol.Required(CONF_API_TOKEN): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
        }
    )


def _reconfigure_mode_schema(current: str) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_CONNECTION_MODE, default=current
            ): SelectSelector(
                SelectSelectorConfig(
                    options=[
                        CONNECTION_MODE_LOCAL,
                        CONNECTION_MODE_AUTO,
                        CONNECTION_MODE_CLOUD,
                    ]
                )
            ),
        }
    )


def _local_login_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_HOST): TextSelector(
                TextSelectorConfig(type=TextSelectorType.TEXT)
            ),
            vol.Required("username"): TextSelector(
                TextSelectorConfig(type=TextSelectorType.TEXT)
            ),
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
        }
    )


def _auto_schema(
    host: str | None = None,
    email: str | None = None,
    device_id: str | None = None,
) -> vol.Schema:
    host_field = (
        vol.Required(CONF_HOST, default=host)
        if host
        else vol.Required(CONF_HOST)
    )
    email_field = (
        vol.Required(CONF_EMAIL, default=email)
        if email
        else vol.Required(CONF_EMAIL)
    )
    device_field = (
        vol.Required(CONF_DEVICE_ID, default=device_id)
        if device_id
        else vol.Required(CONF_DEVICE_ID)
    )
    return vol.Schema(
        {
            host_field: TextSelector(
                TextSelectorConfig(type=TextSelectorType.TEXT)
            ),
            vol.Required(CONF_API_TOKEN): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
            email_field: TextSelector(
                TextSelectorConfig(type=TextSelectorType.EMAIL)
            ),
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
            device_field: TextSelector(
                TextSelectorConfig(type=TextSelectorType.TEXT)
            ),
        }
    )


def _local_token_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_API_TOKEN): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
        }
    )


def _reauth_schema() -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
        }
    )


class SinumHomeAssistantConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the Sinum Home Assistant config flow."""

    VERSION = 1

    async def _validate(
        self, email: str, password: str, device_id: str
    ) -> tuple[dict[str, Any] | None, str | None]:
        client = SinumHomeAssistantClient(
            async_get_clientsession(self.hass),
            email=email,
            password=password,
            device_id=device_id,
        )
        try:
            await client.async_login()
            info = await client.async_get_info()
        except SinumAuthError:
            return None, "invalid_auth"
        except SinumApiError as err:
            text = str(err)
            if "401" in text or "403" in text:
                return None, "invalid_device_id"
            return None, "cannot_connect"
        except SinumHomeAssistantError:
            return None, "cannot_connect"

        uid = str(info.get("uid") or "")
        if uid and uid.lower() != device_id.lower():
            return None, "invalid_device_id"
        if not client.refresh_token:
            return None, "cannot_connect"
        info["_refresh_token"] = client.refresh_token
        return info, None

    async def _validate_local(
        self, host: str, token: str
    ) -> tuple[dict[str, Any] | None, str | None]:
        client = SinumLocalClient(
            async_get_clientsession(self.hass),
            host=host,
            token=token,
        )
        try:
            info = await client.async_get_info()
            await client.async_get_rooms()
        except SinumAuthError:
            return None, "invalid_token"
        except SinumHomeAssistantError:
            return None, "cannot_connect"
        return info, None

    async def _validate_local_login(
        self, host: str, username: str, password: str
    ) -> tuple[
        dict[str, Any] | None,
        str | None,
        str | None,
        str | None,
        str | None,
    ]:
        client = SinumLocalClient(
            async_get_clientsession(self.hass),
            host=host,
            token="",
        )
        try:
            session_token = await client.async_login(username, password)
        except SinumAuthError:
            return None, None, None, None, "invalid_auth"
        except SinumHomeAssistantError:
            return None, None, None, None, "cannot_connect"
        try:
            token_data = await client.async_create_api_token(
                session_token, "Home Assistant"
            )
        except SinumAuthError:
            return None, None, None, None, "invalid_auth"
        except SinumApiError as err:
            text = str(err)
            if "403" in text or "401" in text:
                return None, None, session_token, None, "cannot_create_token"
            return None, None, None, None, "cannot_connect"
        except SinumHomeAssistantError:
            return None, None, None, None, "cannot_connect"
        token = str(token_data.get("token") or "")
        token_id = token_data.get("id")
        info, error = await self._validate_local(host, token)
        if error is not None:
            await self._async_delete_onboarding_token(
                host, session_token, token_id
            )
            return None, None, session_token, token_id, error
        return info, token, session_token, token_id, None

    async def _async_delete_onboarding_token(
        self, host: str, session_token: str | None, token_id: Any
    ) -> None:
        if not session_token or token_id is None:
            return
        client = SinumLocalClient(
            async_get_clientsession(self.hass), host=host, token=""
        )
        try:
            await client.async_delete_api_token(session_token, token_id)
        except SinumHomeAssistantError:
            pass

    async def _async_create_local_entry(
        self, host: str, token: str, info: dict[str, Any]
    ) -> ConfigFlowResult:
        uid = str(info.get("uid") or "").lower()
        unique_id = (
            f"local_{uid}"
            if uid
            else f"local_{normalize_local_host(host).lower()}"
        )
        await self.async_set_unique_id(unique_id)
        self._abort_if_unique_id_configured()
        hub_name = str(info.get("name") or "").strip()
        title = (
            f"Sinum (local) - {hub_name}"
            if hub_name and hub_name.lower() != "sinum"
            else "Sinum (local)"
        )
        return self.async_create_entry(
            title=title,
            data={
                CONF_CONNECTION_MODE: CONNECTION_MODE_LOCAL,
                CONF_HOST: host,
                CONF_API_TOKEN: token,
                CONF_HUB_NAME: str(info.get("name") or ""),
            },
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            mode = str(
                user_input.get(CONF_CONNECTION_MODE, DEFAULT_CONNECTION_MODE)
            )
            if mode == CONNECTION_MODE_LOCAL_LOGIN:
                return await self.async_step_local_login()
            if mode == CONNECTION_MODE_LOCAL:
                return await self.async_step_local()
            if mode == CONNECTION_MODE_AUTO:
                return await self.async_step_auto()
            return await self.async_step_cloud()

        return self.async_show_form(
            step_id="user",
            data_schema=_mode_schema(),
        )

    async def async_step_cloud(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            email = str(user_input[CONF_EMAIL]).strip()
            device_id = str(user_input[CONF_DEVICE_ID]).strip().lower()
            info, error = await self._validate(
                email, str(user_input[CONF_PASSWORD]), device_id
            )
            if error is not None:
                errors["base"] = error
            elif info is not None:
                await self.async_set_unique_id(device_id)
                self._abort_if_unique_id_configured()
                hub_name = str(info.get("name") or "").strip()
                title = (
                    f"Sinum Home Assistant - {hub_name}"
                    if hub_name and hub_name.lower() != "sinum"
                    else "Sinum Home Assistant"
                )
                return self.async_create_entry(
                    title=title,
                    data={
                        CONF_CONNECTION_MODE: CONNECTION_MODE_CLOUD,
                        CONF_EMAIL: email,
                        CONF_DEVICE_ID: device_id,
                        CONF_REFRESH_TOKEN: info["_refresh_token"],
                        CONF_HUB_NAME: str(info.get("name") or ""),
                    },
                )

        return self.async_show_form(
            step_id="cloud",
            data_schema=_user_schema(),
            errors=errors,
            description_placeholders={"device_id_example": DEVICE_ID_EXAMPLE},
        )

    async def async_step_auto(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            token = str(user_input[CONF_API_TOKEN]).strip()
            email = str(user_input[CONF_EMAIL]).strip()
            device_id = str(user_input[CONF_DEVICE_ID]).strip().lower()
            local_info, local_error = await self._validate_local(host, token)
            cloud_info, cloud_error = await self._validate(
                email, str(user_input[CONF_PASSWORD]), device_id
            )
            if local_error is not None:
                errors["base"] = local_error
            elif cloud_error is not None:
                errors["base"] = cloud_error
            elif local_info is not None and cloud_info is not None:
                await self.async_set_unique_id(device_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Sinum (auto)",
                    data={
                        CONF_CONNECTION_MODE: CONNECTION_MODE_AUTO,
                        CONF_HOST: host,
                        CONF_API_TOKEN: token,
                        CONF_EMAIL: email,
                        CONF_DEVICE_ID: device_id,
                        CONF_REFRESH_TOKEN: cloud_info["_refresh_token"],
                        CONF_HUB_NAME: str(cloud_info.get("name") or ""),
                    },
                )

        return self.async_show_form(
            step_id="auto",
            data_schema=_auto_schema(),
            errors=errors,
            description_placeholders={"device_id_example": DEVICE_ID_EXAMPLE},
        )

    async def async_step_local_login(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            username = str(user_input["username"]).strip()
            password = str(user_input[CONF_PASSWORD])
            (
                info,
                token,
                session_token,
                token_id,
                error,
            ) = await self._validate_local_login(host, username, password)
            if error is not None:
                errors["base"] = error
            elif info is not None and token is not None:
                try:
                    return await self._async_create_local_entry(
                        host, token, info
                    )
                except AbortFlow:
                    await self._async_delete_onboarding_token(
                        host, session_token, token_id
                    )
                    raise

        return self.async_show_form(
            step_id="local_login",
            data_schema=_local_login_schema(),
            errors=errors,
        )

    async def async_step_local(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            token = str(user_input[CONF_API_TOKEN]).strip()
            info, error = await self._validate_local(host, token)
            if error is not None:
                errors["base"] = error
            elif info is not None:
                return await self._async_create_local_entry(
                    host, token, info
                )

        return self.async_show_form(
            step_id="local",
            data_schema=_local_schema(),
            errors=errors,
            description_placeholders={"device_id_example": DEVICE_ID_EXAMPLE},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        current = str(
            entry.data.get(CONF_CONNECTION_MODE, DEFAULT_CONNECTION_MODE)
        )
        if current not in (CONNECTION_MODE_LOCAL, CONNECTION_MODE_CLOUD):
            current = CONNECTION_MODE_LOCAL
        if user_input is not None:
            mode = str(user_input[CONF_CONNECTION_MODE])
            if mode == CONNECTION_MODE_LOCAL:
                return await self.async_step_reconfigure_local()
            if mode == CONNECTION_MODE_AUTO:
                return await self.async_step_reconfigure_auto()
            return await self.async_step_reconfigure_cloud()

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_reconfigure_mode_schema(current),
        )

    async def async_step_reconfigure_local(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            token = str(user_input[CONF_API_TOKEN]).strip()
            info, error = await self._validate_local(host, token)
            if error is not None:
                errors["base"] = error
            elif info is not None:
                uid = str(info.get("uid") or "").lower()
                unique_id = (
                    f"local_{uid}"
                    if uid
                    else f"local_{normalize_local_host(host).lower()}"
                )
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=unique_id,
                    data={
                        CONF_CONNECTION_MODE: CONNECTION_MODE_LOCAL,
                        CONF_HOST: host,
                        CONF_API_TOKEN: token,
                        CONF_HUB_NAME: str(info.get("name") or ""),
                    },
                )

        return self.async_show_form(
            step_id="reconfigure_local",
            data_schema=_local_schema(str(entry.data.get(CONF_HOST) or "")),
            errors=errors,
        )

    async def async_step_reconfigure_auto(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = str(user_input[CONF_HOST]).strip()
            token = str(user_input[CONF_API_TOKEN]).strip()
            email = str(user_input[CONF_EMAIL]).strip()
            device_id = str(user_input[CONF_DEVICE_ID]).strip().lower()
            local_info, local_error = await self._validate_local(host, token)
            cloud_info, cloud_error = await self._validate(
                email, str(user_input[CONF_PASSWORD]), device_id
            )
            if local_error is not None:
                errors["base"] = local_error
            elif cloud_error is not None:
                errors["base"] = cloud_error
            elif local_info is not None and cloud_info is not None:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=device_id,
                    data={
                        CONF_CONNECTION_MODE: CONNECTION_MODE_AUTO,
                        CONF_HOST: host,
                        CONF_API_TOKEN: token,
                        CONF_EMAIL: email,
                        CONF_DEVICE_ID: device_id,
                        CONF_REFRESH_TOKEN: cloud_info["_refresh_token"],
                        CONF_HUB_NAME: str(cloud_info.get("name") or ""),
                    },
                )

        return self.async_show_form(
            step_id="reconfigure_auto",
            data_schema=_auto_schema(
                str(entry.data.get(CONF_HOST) or ""),
                str(entry.data.get(CONF_EMAIL) or ""),
                str(entry.data.get(CONF_DEVICE_ID) or ""),
            ),
            errors=errors,
            description_placeholders={"device_id_example": DEVICE_ID_EXAMPLE},
        )

    async def async_step_reconfigure_cloud(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            email = str(user_input[CONF_EMAIL]).strip()
            device_id = str(user_input[CONF_DEVICE_ID]).strip().lower()
            info, error = await self._validate(
                email, str(user_input[CONF_PASSWORD]), device_id
            )
            if error is not None:
                errors["base"] = error
            elif info is not None:
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=device_id,
                    data={
                        CONF_CONNECTION_MODE: CONNECTION_MODE_CLOUD,
                        CONF_EMAIL: email,
                        CONF_DEVICE_ID: device_id,
                        CONF_REFRESH_TOKEN: info["_refresh_token"],
                        CONF_HUB_NAME: str(info.get("name") or ""),
                    },
                )

        return self.async_show_form(
            step_id="reconfigure_cloud",
            data_schema=_user_schema(
                str(entry.data.get(CONF_EMAIL) or ""),
                str(entry.data.get(CONF_DEVICE_ID) or ""),
            ),
            errors=errors,
            description_placeholders={"device_id_example": DEVICE_ID_EXAMPLE},
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        if (
            entry.data.get(CONF_CONNECTION_MODE, DEFAULT_CONNECTION_MODE)
            == CONNECTION_MODE_LOCAL
        ):
            return await self.async_step_reauth_local()
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            info, error = await self._validate(
                entry.data[CONF_EMAIL],
                str(user_input[CONF_PASSWORD]),
                entry.data[CONF_DEVICE_ID],
            )
            if error is not None:
                errors["base"] = error
            elif info is not None:
                return self.async_update_reload_and_abort(
                    entry,
                    data={
                        **entry.data,
                        CONF_REFRESH_TOKEN: info["_refresh_token"],
                        CONF_HUB_NAME: str(info.get("name") or ""),
                    },
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=_reauth_schema(),
            errors=errors,
        )

    async def async_step_reauth_local(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = str(user_input[CONF_API_TOKEN]).strip()
            info, error = await self._validate_local(
                entry.data[CONF_HOST], token
            )
            if error is not None:
                errors["base"] = error
            elif info is not None:
                return self.async_update_reload_and_abort(
                    entry,
                    data={
                        **entry.data,
                        CONF_API_TOKEN: token,
                        CONF_HUB_NAME: str(info.get("name") or ""),
                    },
                )

        return self.async_show_form(
            step_id="reauth_local",
            data_schema=_local_token_schema(),
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(config_entry: Any) -> OptionsFlow:
        return SinumHomeAssistantOptionsFlow()


class SinumHomeAssistantOptionsFlow(OptionsFlow):
    """Options for polling and optional platforms."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_SCAN_INTERVAL,
                        default=options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                        ),
                    ): vol.All(
                        vol.Coerce(int),
                        vol.Range(
                            min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL
                        ),
                    ),
                    vol.Optional(
                        CONF_ENABLE_WEATHER,
                        default=options.get(CONF_ENABLE_WEATHER, True),
                    ): bool,
                    vol.Optional(
                        CONF_ENABLE_SYSTEM_MODULES,
                        default=options.get(
                            CONF_ENABLE_SYSTEM_MODULES, True
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_ENABLE_SCHEDULES,
                        default=options.get(
                            CONF_ENABLE_SCHEDULES, True
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_ENABLE_WTP_DIAGNOSTICS,
                        default=options.get(
                            CONF_ENABLE_WTP_DIAGNOSTICS, False
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_BRIDGE_ENABLED,
                        default=options.get(CONF_BRIDGE_ENABLED, True),
                    ): bool,
                    vol.Optional(
                        CONF_BRIDGE_LABEL,
                        default=options.get(
                            CONF_BRIDGE_LABEL, DEFAULT_BRIDGE_LABEL
                        ),
                    ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                    vol.Optional(
                        CONF_BRIDGE_ROOM_ID,
                        default=options.get(CONF_BRIDGE_ROOM_ID, 0),
                    ): vol.All(vol.Coerce(int), vol.Range(min=0)),
                }
            ),
        )

# Configuration

Configuration is done entirely in the Home Assistant UI.

## Connection modes

Choose the transport in the config flow:

| Mode | When | Credentials |
|---|---|---|
| **Local — sign in (recommended)** | HA and hub share a network | hub address + local hub account; HA creates an integration token named "Home Assistant" |
| **Local — existing token** | you already created a token | hub address + integration token |
| **Automatic (local → cloud → local)** | resilience against local failures | both local and cloud credentials; local preferred, cloud fallback, automatic recovery |
| **Sinum Cloud** | remote hub / no local API | Sinum e-mail, password, cloud device ID (`uid`) |

The local password is used only during onboarding; only the integration token is
stored. In cloud mode only the OAuth `refresh_token` is stored. Ethernet vs
Wi-Fi is not a separate integration mode: HA uses the hub's local address and
the hub chooses its network interface.

Use **Reconfigure** to change the mode, host or token without deleting the entry;
entities, devices and bridge mappings are preserved.

## Options

Open **Settings → Devices & Services → Sinum Home Assistant → Configure**.

| Option | Default | Range | Notes |
|---|---:|---:|---|
| Polling interval | 30 s | 15–300 s | One full update cycle; local WebSocket push is ~1 s. |
| Enable weather | on | — | Adds the weather entity and forecast. |
| Enable system modules | on | — | Adds extenders, transceivers and their diagnostics. |
| Enable schedules | on | — | Adds thermal schedules and their activity state. |
| Expose to Sinum | on | — | Enables the optional HA/Z2M bridge selection. |
| HA selection label | `sinumbridge` | text | Devices/entities with this HA label are exposed by the bridge. Legacy `sinum` is accepted for LAB compatibility. |
| Target Sinum room | `0` | 0+ | Room ID used when the bridge creates new virtual devices; `0` skips room assignment. |

Changing options reloads the config entry and restarts the bridge. The bridge
runs inside the integration (async HA event bus + Sinum REST/STOMP in cloud
mode, REST + `/api/v1/ws` in local mode); it no longer requires external
systemd workers. Disabling weather or system modules
removes their entities from the registry; enabling them again recreates the
entities with the same unique IDs. Entity history is preserved.

## Reauthentication

If the cloud refresh token becomes invalid, Home Assistant shows a repair action.
For local/auto entries, a revoked local token can be replaced through the local
reauth flow or **Reconfigure**; in auto mode a local outage can also fall back to
cloud while the hub is unreachable.

## Multiple hubs

Each Sinum hub is a separate config entry. The cloud device ID is used as the
unique identifier, so adding the same hub twice is blocked.

## Removing

Remove the integration from **Settings → Devices & Services**. This deletes the
config entry, devices and entities created by the integration. Areas and their
other entities are not removed.

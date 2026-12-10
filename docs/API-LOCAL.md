# Sinum Local API — research and roadmap

Last verified: 2026-11-12 (Europe/Warsaw).

This document records the local-API findings from the official TECH resources
and community projects. It is a roadmap, not a statement that the local
transport is enabled in the current integration.

## Official resources

- REST API reference: <https://apidocs.sinum.tech/> — **Sinum Central Device
  Local API**, OpenAPI 3.0, local server `http://{host}/api/v1`.
- Local Swagger snapshots published in the official
  <https://github.com/techsterowniki/sinum-mcp> repository
  (`swagger/e-home-main.json`, `e-home-pm.json`, `e-home-go.json`).
- Lua API manual:
  <https://www.techsterowniki.pl/!uploads/SINUM/LUA_user_manual.pdf>.
- Official MCP server:
  <https://github.com/techsterowniki/sinum-mcp> — MIT, API-token auth,
  `/devices` and `/scenes` operations.

## Authentication

The local API supports:

1. **Static API token** (preferred for integrations) — created in the Sinum
   web UI under **Settings → System → Integrations → External integration
   tokens** (or via `/settings/api-token` with an authenticated session).
2. **Username + password** — `POST /api/v1/login`, then `POST /api/v1/refresh`
   with the returned refresh token.
3. **Cloud login** — `POST /api/v1/cloud-login`.

Static tokens do not expire and can be revoked independently of the account
password.

## Relevant endpoints

| Area | Endpoint(s) | Possible use |
|---|---|---|
| Hub info | `GET /api/v1/info` | Setup probe, firmware and feature flags. |
| Rooms / floors | `GET /api/v1/rooms`, `/floors` | Area mapping. |
| Virtual devices | `GET/PATCH /api/v1/devices/virtual` | Thermostats, relays, gates, dimmers, AC modules. |
| WTP / SBUS / SLink / LoRa / Modbus | `/devices/{bus}` | Native sensors, relays, covers, fans, energy meters. |
| Custom Lua modules | `/devices/custom-device-module` | AC module and future custom devices. |
| Video | `/devices/video`, `/devices/video/{id}/snapshot`, `/stream` | Camera snapshots and WebRTC live view. |
| Scenes | `GET /scenes`, `POST /scenes/{id}/activate` | Scene buttons and services. |
| Schedules | `GET/PATCH /schedules` | Read-only schedule summary and optional writes. |
| Weather | `GET /weather` | Local weather data. |
| Energy Center | `/energy-center/*` | Diagnostics and future energy entities. |
| Alarm | `/devices/alarm-system` | Alarm zones and arm/disarm. |
| Variables | `/lua/variables` | Numeric Lua environment values. |

The local API also exposes a WebSocket transport (`/api/v1/ws` in the
community implementation; the official Go process exposes `/ws`) with
`device_state_changed` events. A reconnect must trigger a full REST refresh.
## Current status — local transport implemented (2026-12-09)

Local transport is implemented in the integration (`connection_mode: local`,
host + static token) and was validated against a reachable Sinum
`sinum_lite` hub on the same LAN as a dedicated test Home Assistant.

Confirmed behaviour:

- `GET /api/v1/info` is public; every other endpoint requires authentication.
- Local login: `POST /api/v1/login` with **`username`** + `password` (the
  `login` field was rejected on the tested firmware). The response contains
  `session` and `refresh_token`.
- Requests accept `Authorization: <session>` and `Authorization: Bearer
  <token>`.
- Static integration tokens are created in the UI under
  **Settings → System → Integrations → Add token for integration**
  (`POST /api/v1/settings/api-token`). On the tested firmware this token has the
  `ROLE_API_TOKEN` role: it can read devices but `/settings/api-token` and
  `/users` return `403`.
- WebSocket endpoint: `ws://<host>/api/v1/ws?access_token=<token>`.
  Implemented in the integration (`local_stream.py`); device, scene and
  automation events trigger a debounced refresh. Measured refresh latency on
  the lab hub is ~0.9–1.3 s (vs 30 s polling). Since 1.24.0 the same events
  feed the bridge for Sinum→HA relay/light/blind/custom-module updates.
- Local onboarding can log in with `username` + `password`, then create a
  static integration token via `POST /settings/api-token` (name only; response
  contains `id` and `token`). The integration stores the token and deletes it
  again if onboarding is aborted. Validated on the lab hub 2026-12-10.
- Read-only endpoints validated: `/rooms`, `/floors`, `/devices`,
  `/devices/virtual`, `/parent-devices`, `/scenes`, `/weather`, `/schedules`,
  `/energy-center/*`, `/lua/variables`.
  `/maintenance-manager/status` returned `404` on the lab firmware and is
  treated as “not available”.
- A controlled write (`PATCH /devices/wtp/<id>`) changed a relay state and was
  restored; polling picked up the new state on the next cycle.

**Decision (2026-12-10):** local REST is the **default and recommended** path
for new entries when the hub is on the same network (Ethernet or Wi-Fi). Cloud
remains available as a fallback for remote hubs or when the local API is
unavailable. Since 1.27.0 an **automatic mode** stores both profiles, prefers
local, switches to cloud on local errors and probes local every 30 s to return
automatically. After a switch the bridge reconciles controllable states from
Sinum (1.27.1). Existing entries keep their mode. Local WebSocket push is
implemented (~1 s).

## Recommended next steps

1. [x] Add a **connection mode: cloud / local** to the config flow. Local is now
   the default onboarding path; it supports signing in to the hub to create an
   integration token automatically, or using an existing token.
2. [x] Reuse the existing normalized data model; local `/devices` groups match
   the cloud groups closely and were validated on real hardware.
3. [x] Add local WebSocket push (`/api/v1/ws`), with exponential backoff and a
   full REST refresh after reconnect. Implemented in 1.11.0/1.13.0; device,
   scene and automation events refresh the coordinator (~1 s).
4. [ ] Add camera entities only for hub video devices using the local snapshot
   and WebRTC endpoints; do not route arbitrary Frigate cameras through Sinum.
5. [ ] Prefer read-only entities and explicit writes; keep administrative
   endpoints (users, backup, network, reboot, firmware install) out of HA.
6. [ ] Add contract tests from the official OpenAPI snapshots.

## Licensing note

The ideas above come from the official TECH API/MCP resources and public
documentation. The `Sinapse` community integration was reviewed only for
compatibility concepts; its source is proprietary, so no code was copied.
`tech-controllers` targets the **eModul** API, not Sinum, and was used only as
a quality/engineering reference.

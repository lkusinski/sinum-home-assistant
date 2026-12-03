# Runtime review — 2026-12-03

Scope: the target Home Assistant instance at Bursztynowa 7 and the
`sinum_home_assistant` integration. This is an operational review, not a new
release note.

## Snapshot

- Integration loaded; **324 Sinum entities**, **13 rooms**, **32 Lua modules**.
- Bridge mapping: **107** entries; stream connected; last HA/Sinum events and
  reconciliation visible in diagnostics.
- Installed version before this review: **1.9.0**; GitHub latest release was
  **1.8.0**, so the deployed code was ahead of source control.
- At startup the bridge reported a transient high offline count while HA/MQTT
  entities were still becoming available; the long-running state before the
  restart was 8 offline mapped entities.
- Energy Center entities were partially `unknown`/zero (PV, production, export)
  while grid/building/battery values were present. This appears to be source
  data availability, not an exception.
- No camera can be added through the cloud API: the hub LAN only exposes a
  non-ONVIF Hikvision device; the Frigate stream is not on that LAN. Local API
  access remains unavailable.

## Findings

1. **Release hygiene (P0).** The 1.9.0 cover work was uncommitted while B7 was
   already running it. The tree was cleaned by committing 1.9.0, running CI and
   publishing the release.
2. **Heat-pump 422s (P1).** Logs showed repeated
   `target_temperature_indoor: Parameter exceeds maximum range` for module 34.
   The HA climate target was **36.0 °C**, while the Sinum module reported
   `target_temperature_indoor=320` (32.0 °C) and a reported maximum of 1000.
   The module-reported maximum is therefore not the effective indoor limit;
   the bridge now clamps to reported min/max and rate-limits the warning to one
   per entity per five minutes. The effective Sinum indoor limit still needs
   confirmation before auto-clamping to a guessed value, because lowering the
   target would command the real heat pump.
3. **Health reporting (P1).** `bridge_health` could say `ok` while `last_error`
   was populated. Health now tracks `last_error_at`, clears reconcile/stream
   errors after success and reports `degraded` for recent errors.
4. **Blind state (P2).** Sinum→HA blind updates now prefer `current_position`
   over the requested target position.
5. **Tests (P2).** Added pure tests for temperature clamping, health error
   windows and blind position selection. Full bridge integration tests remain
   a gap.
6. **Energy Center (P3).** Availability flags are handled by the API client;
   remaining zero/unknown values need source-data validation before adding
   dashboard examples.
7. **Local API/cameras (P3).** Blocked by network access; documented in
   `API-LOCAL.md` and `CAMERA.md`.

## LAB cleanup — real devices removed (2026-12-03)

The LAB bridge had been created from real Zigbee2MQTT/remote-HA devices from
Wiśniowa and Agrestowa. These are not LAB hardware and must not live in the
Bursztynowa LAB rooms.

- Removed **98** real mappings (91 MQTT, 2 remote-HA, 5 stale entries).
- Removed the `sinum` label from **33** real devices; no MQTT/remote device has
  a bridge label now.
- Deleted **96** bridge-owned Sinum virtual devices plus the W9 AC/heat-pump
  modules (33/34) and their parent devices.
- Kept only **9 local LAB test mappings** (fake gate, lamp, temperature,
  humidity, two blind/cover helpers).
- Bridge health after cleanup: `ok`, **9 mappings**, **0 offline**, no error.
- The real W9 heat pump is no longer mapped; the HA entity itself remains in B7
  via `remote_homeassistant`, but it is disconnected from Sinum LAB.

The mapping is backed up on the B7 HA host as
`.storage/sinum_home_assistant.bridge.bak_lab_cleanup_*`.

## Cross-site source links disabled (2026-12-03)

For safety, the B7 source links to the other sites are now disabled, not
deleted:

- `remote_homeassistant` config entry disabled and its YAML block commented
  out in `/config/configuration.yaml`.
- `mqtt` config entry (broker `192.168.1.136`) disabled.
- Direct ESPHome `Toshiba Estia R410A` config entry disabled.
- Existing W9/Agrestowa entities remain in the registry only as unavailable;
  they cannot be controlled.
- The Generic Camera `camera.kamera_230_prod` remains available as a read-only
  camera; it is not connected to Sinum LAB.

Backups before disabling:

- HA: `/config/backups/b7-before-crosssite-disable_20261203_124059.tar.gz`
- local secure copy: `/home/dev/homeassistant-b7/backups/b7-before-crosssite-disable_20261203_124059.tar.gz`
- YAML: `/config/configuration.yaml.bak_crosssite_20261203_124206`

Re-enable only deliberately; the disabled entries still contain their stored
credentials, so revoke/rotate tokens at the source if the disable is permanent.

## Recommended next work

1. Add HA-level bridge tests (health, echo suppression, heat pump, momentary
   gate, availability, reconnect).
2. Add a config-entry reconfigure flow and make the options direction/exclusion
   model explicit.
3. Validate Energy Center values against a known source and add dashboard
   examples only for confirmed fields.
4. Keep local API and camera support as a documented roadmap until the hub LAN
   or the owner's network access is available.

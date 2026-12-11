# Project state and refactor plan

Last updated: 2026-12-11 01:30 CET (Europe/Warsaw)

This document is the hand-off snapshot for the current work. It separates the
Home Assistant integration from the experimental Z2M/HA bridge and records the
planned refactor. No credentials belong in this file.

## Current state (2026-12-10)

- Released **1.30.0**: firmware update install for SBUS/SLink/system modules;
  diagnostics audit (`docs/DIAGNOSTICS-AUDIT.md`).
- Released **1.29.0**: Modbus car-charger controls (current limit, charge
  time, postpone time, start/stop).
- Released **1.28.0**: read-only Modbus sensors for temperature, energy
  meters, inverters, batteries and car chargers (mock-tested).
- Released **1.27.1**: after a transport switch the bridge reconciles
  controllable states from Sinum, closing the lost-event window.
- Released **1.27.0**: automatic local→cloud→local transport failover with
  bridge/stream restart and 30 s local recovery probe; 44 tests. Lab verified
  live IP change, HA restart with local down, and a 2-minute stable auto-local
  run (0 unavailable, 0 reconnects).
- Released **1.26.0**: LoRa temperature/humidity/opening devices plus battery
  and signal diagnostics; relay/smoke/flood/two-state already covered.
- Released **1.25.0**: alarm zones (`alarm_control_panel`) and fan coils
  (`fan`) with virtual mock-hub tests. 41 tests.
- Released **1.24.0**: local bridge consumes `/api/v1/ws` for Sinum→HA
  relay/light/blind/custom-module updates; reconfigure flow changes transport
  without deleting the entry. 41 tests.
- Released **1.23.0**: **local-first onboarding** is now the default (local
  sign-in creates an integration token automatically; existing-token and cloud
  flows remain). Cloud is a fallback for remote hubs. 41 tests.
- Released **1.22.1**; 50+ releases total, Polish release notes first plus an
  English section.
- Lab VM127: integration **1.30.0**, **150 entities / 52 devices**, bridge
  health `ok`, **7 mappings**, **0 unavailable**, auto-local transport. The lab
  central runs **WiFi-only** (`Wimex sc`, static 192.168.1.241/24, Ethernet
  disconnected) and is also registered in Sinum Cloud as `Walizka 2 (LAB)`.
- **Radiator actuator G-X** paired (id 26, parent 10): number/sensors/button,
  tested 40/20/1% and calibration; battery monitored.
- **Local bridge** consumes `/api/v1/ws` for Sinum→HA relay/light/blind/pumps;
  cloud bridge uses STOMP/SockJS. Mapping lifecycle prunes labels and removes
  bridge-owned virtual devices.
- **Auto failover** local→cloud→local tested with live IP change, HA restart
  with local down, central reboot and recovery; bridge/stream restart and
  state reconcile are implemented.
- **Hardware diagnostics** audited: WTP signal 26/26, battery where reported;
  software versions and update availability exposed. SBUS/SLink/system-module
  update install is supported; WTP update remains app-only (not executed on the
  real SBUS panel).
- Camera in the lab recovered after a transient Frigate source outage:
  the central now connects **directly to Joolink** at `192.168.1.230:554`,
  path `/live/ch00_1` (HEVC 640×360). Central, cloud and HA snapshots return
  200. The main HEVC 2560×1920 may still return 500; the sub-stream is used.
- Remaining lab-dependent test: physical WTP/SBUS button press. Hardware not
  present for Satel alarm, fan coil, OCPP, LoRa/Modbus/SLink/TECH, WebRTC/NVR.


## Components

### Home Assistant integration

- Domain: `sinum_home_assistant`
- Manifest version: `1.30.0`
- Source: `custom_components/sinum_home_assistant/`
- Direction: **Sinum → Home Assistant** with **local** (default/recommended;
  REST + WebSocket, host + token, Ethernet or Wi-Fi), **cloud** (fallback;
  OAuth + polling) and **auto** (local-first failover) transports, one
  coordinator and one normalized data model.
- Main building blocks:
  - `api.py` — cloud OAuth client and local API client
    (`SinumLocalClient`) sharing a common endpoint mixin.
  - `coordinator.py` — 15–300 s polling (default 30 s).
  - `data.py` — normalized Sinum device groups; filters `integration_uid:
    z2m-bridge` so bridge-owned virtual devices do not come back to HA.
  - `alarm_control_panel.py` (Satel zones), `fan.py` (SBus/WTP fan coils),
  - `climate.py`, `cover.py` (blinds, gates, blind integrators), `camera.py`, `lock.py`, `number.py` (radiator + analog output), `light.py` (modules + dimmer/RGB integrators), `button.py` (radiator calibration), `event.py` (buttons), `event.py` (WTP/SBUS buttons),
    `sensor.py`, `binary_sensor.py`, `switch.py`, `scene.py`, `update.py`,
    `weather.py` — entity platforms.
  - `camera_utils.py` — pure camera stream URL and snapshot helpers.
  - `services.py` — `set_virtual_temperature`, `refresh`.
  - `entity.py` — device hierarchy, area assignment, cleanup.
  - `bridge.py` — native async bridge: mapper, HA event bus, Sinum REST and
    STOMP/SockJS stream, echo suppression, reconciliation.
  - `local_stream.py` — local WebSocket listener (`/api/v1/ws`) that
    debounces coordinator refreshes on device/scene/automation events.
  - `cover_utils.py` — pure cover helpers: HA position normalization, Sinum
    blind/gate values, gate commands and the blind-controller Lua snippet.
- Direction: **Sinum → Home Assistant** (polling) and optional bidirectional
  **HA/Z2M ↔ Sinum** bridge.

### Z2M/HA bridge (integration-owned)

- Runtime source: `custom_components/sinum_home_assistant/bridge.py`.
- Direction: **HA/Z2M → Sinum** and **Sinum → HA**.
- Mapper uses the configured HA label (default `sinumbridge`, legacy `sinum`)
  and optional Sinum room. Mapping is persisted in HA storage; the first start
  imports `bridge/mapping.json` if present.
- Legacy/reference only: `bridge/map_z2m.py`, `bridge/z2m_to_sinum.py`,
  `bridge/event_worker.py`, systemd examples. They are no longer required.
- `bridge/mapping.json` remains the current LAB mapping snapshot (97 entries).

### Sinum-side test assets

- `docs/SINUM-LUA-MODULES.md` documents custom-device modules, property
  behavior and commands.
- The LAB bench contains:
  - native virtual thermostat, gate, wicket, integrators, heat-pump manager,
  - 32 Lua custom-device modules (AC, relay, dimmer, RGB, sensors, meters,
    valve, radiator actuator, etc.),
  - all 11 custom-device UI element types.

## Current runtime topology

- **Target HA:** destination Home Assistant instance.
  It has the Generic Camera using Frigate snapshot/HTTP and RTSP.
- **Source Z2M HA:** source of read-only Z2M/MQTT data; not modified
  by this project.
- **Sinum:** cloud API `https://backend.prd.sinum24.com` for the target hub.
  A separate **local lab** Home Assistant on the same LAN as a Sinum
  service-case hub validates the local REST + WebSocket transport; cloud and
  local entries can coexist and share the same entity/data model. Local WebSocket
  push refreshes entities in ~1 s; native covers, scenes and automations are
  exposed for the real lab hardware.
- **CT310:** legacy bridge host. The systemd services are
  stopped/disabled after the integration-owned bridge went live; secrets remain
  in `/home/dev/.config/sinum-z2m.env` (600) as reference.

## Current LAB rooms and ownership

- **LAB Diagnostic (11):** mostly diagnostic analog/energy/battery devices and the
  unavailable test light.
- **LAB Active (12):** working lights, contacts and relays.
- **LAB Virtual (13):** 32 Lua modules and local fake helpers.
- Every bridge-created virtual device is marked with
  `integration_uid: z2m-bridge`; the integration ignores those devices.

## Reliability fixes from the 2026-11-10..17 observation window

- **One request in flight:** the cloud rejects concurrent calls with
  `HTTP 429: Device ... already has a request in flight`. All requests now pass
  through a single lock in `api.py`; 429/5xx are retried with backoff and 401
  forces one token refresh.
- **Background bridge tasks:** the event stream, reconciliation and initial
  sync are Home Assistant background tasks, so they do not block the bootstrap
  phase (previously logged as "Setup timed out for bootstrap").
- **Event-loop safety:** the coordinator area listener is a `@callback`.
- **Momentary gates (1.3.0):** native Sinum button + contact-state text,
  script-based action, 3 s watchdog and 1 s debounce.
- **Availability (1.3.2):** `unavailable`/`unknown` HA entities set the Sinum
  custom-device status to `offline` via the Lua `set_availability` command;
  Sinum actions are ignored while offline.
- **Metadata refresh (1.4.1):** mapping names/units are repaired from
  UTF-8/Latin-1 mojibake, and Sinum virtual device names follow the current HA
  friendly name on reconcile.
- **Custom-module cleanup (1.14.2):** when a Sinum custom device module
  disappears, its `custom_module_*` entities and orphan
  `custom_device_module_*` device are removed on setup/reload.
- **Registry cleanup (1.4.2):** HA devices for bridge-owned/legacy virtual
  Sinum devices without entities are removed on setup; dimmer/RGB lights share
  the module device instead of creating a second one.
- **Area refresh (1.5.1):** moving a device between Sinum rooms updates its HA
  area when the current HA area is one of the Sinum rooms; manual HA-only
  areas are kept.

## Current bridge behavior

- Selection uses the integration option label (currently `sinumbridge`), with
  legacy `sinum` accepted for existing LAB devices.
- HA→Sinum is event-driven; reconciliation runs every 60 s as a fallback.
- Local mode: Sinum→HA events arrive over `/api/v1/ws` and are handled by the
  same bridge event path as cloud STOMP/SockJS.
- Sinum→HA handles:
  - relays (`relay_switch`, including local virtual relays),
  - lights (`color_picker`; RGB/color-temperature normalization),
  - the AC `custom_device_module` module in LAB Wirtualne (module 1),
  - custom module state changes through a short suppression window.
- Stats:
  - custom devices do not store statistics by default,
  - LAB temp/humidity sensors have Lua `statistics:addPoint`,
  - LAB lights have state/brightness points, contacts have state points,
  - gate-managed relay 121 does not produce a relay point,
  - charts still require a statistics query in the Sinum UI.

## Target product direction

The LAB rooms are a test environment, not a product limitation. The target is a
general, configurable bridge.

### Configuration target

An integration options flow should expose:

1. **Expose to Sinum** — enabled/disabled.
2. **Selection label** — default **`sinumbridge`** (HA device/entity label),
   with optional legacy `sinum` compatibility.
3. **Direction** — HA→Sinum or bidirectional.
4. **Target Sinum room** — optional, otherwise derive from the HA area.
5. **Excluded domains/entities** — diagnostics, hidden/disabled entities.

The bridge should select devices by label, not by hard-coded rooms. The label
must be applied only to the devices/entities the user wants in Sinum.

### Architecture target

The external systemd bridge was a prototype. It is now implemented as an
optional part of the integration (one config entry), so the options flow is
authoritative and mapping/config are owned by Home Assistant. The scripts in
`bridge/` remain only as a reference implementation.

## Research snapshot — 2026-11-19

Read-only probing of the cloud API and the current target runtime:

- **Energy Center:** `flow-monitor`, `energy-consumption` and
  `energy-storage` are available; `energy-production` can be
  `available: false`; prices may be empty. The integration does not expose
  these yet. Details and an implementation plan:
  [`ENERGY-CENTER.md`](ENERGY-CENTER.md).
- **Automations/scenes:** the cloud API has `/automations` and `/scenes`.
  A normal target hub may have a small number of automations and no scenes;
  the integration does not expose either yet.
- **Marketplace/updates:** `POST /proxy/marketplace/check-updates` works and
  is safe to call; custom devices can expose `software_status` and
  `update_details`. Per-device `check-update` is not exposed through the cloud
  proxy. Automatic updates are intentionally not performed.
- **Maintenance:** `GET /maintenance-manager/status` is available outside the
  `/proxy` prefix and is exposed as a HA binary sensor (1.6.0).
- **Bridge:** the target mapping has ~100 entries across `momentary`, `relay`,
  `light`, `ac_module`, `heat_pump`, sensors and binary sensors. The AC and
  heat-pump bridges are live and tested.
- **Covers (2026-11-19):** HA `cover` entities are supported. Roller blinds
  use a `blind_controller` Lua module (0–100%, `target_opening` mirrored to
  `current_opening`). Native Sinum `gate` devices (`garage_gate`,
  `sliding_gate`) can be mapped manually with `full_open`/`close`/`stop` and a
  contact sensor. Both directions were tested live on the LAB bench, including
  auto-creation for entity/device labels and an end-to-end virtual garage gate.
- **Cameras (2026-12-09):** local API supports adding a generic RTSP video
  parent (`POST parent-devices/video`, `video_type=rtsp`, `url` as a path).
  Integration 1.14.0 exposes Sinum `video`/`ip_camera` devices as HA `camera`
  entities (base64 snapshot + RTSP stream). Lab test with a production Frigate
  camera: main HEVC 2560×1920 snapshot failed on the hub, the HEVC 640×360
  substream (`/kamera_230_sub`) works; ONVIF discovery found no ONVIF devices.
  The cloud path remains limited (ONVIF not visible, generic parent rejected).

### Next priorities

Runtime review from 2026-12-03: [`RUNTIME-REVIEW-2026-12-03.md`](RUNTIME-REVIEW-2026-12-03.md).

1. **Energy Center → HA** — implemented in 1.7.0: PV/grid/building/battery
   power, SOC/status, consumption/production today/total, grid export,
   storage counters and currency. Next: dashboard examples and optional
   price parsing.
2. **Bridge health and tests** — health sensor with mapping counts, offline
   devices and last events is implemented in 1.8.0. Still to add: automated
   echo/momentary/heat-pump tests and a long-run reconnect test.
3. **Sinum automations/scenes** — expose run/enable and scene activation.
4. **Module controls** — covers/blinds are implemented in 1.9.0 (blind
   module and native gate). Remaining: valve/radiator/car charger/DHW/inverter/
   button; AC preset/swing; heat-pump mode/DHW/current temperature.
5. **Custom-device update status** — read-only update entities/sensors; never
   auto-update.
6. **Configuration and UX** — direction, exclusions, per-entity overrides,
   module opt-in, release automation.
7. **Performance** — sensor coalescing and request metrics to keep cloud
   load predictable.

Still blocked or out of scope: Sinum dashboard widgets (API limitations),
camera/NVR in Sinum over the cloud (local RTSP works), and auto-creating a native Sinum gate
(requires relay/contact associations; use a blind module automatically or map
an existing gate manually). Local REST and WebSocket push are implemented.

## Refactor phases

### Phase 0 — CI and documentation (done)

- HACS job skipped for private repositories; hassfest and lint remain active.
- README/bridge docs updated to present LAB as a test deployment.
- Project state and target plan recorded here.

### Phase 1 — configurable selection (implemented, live in target setup)

- Integration options now expose `bridge_enabled`, `bridge_label` (default
  `sinumbridge`), and `bridge_room_id`.
- The integration publishes a diagnostic
  `sensor.sinum_home_assistant_bridge_configuration` with
  `sinum_bridge_config: true`, `enabled`, `label`, and `room_id`.
- The legacy `map_z2m.py` read that diagnostic sensor and fell back to the
  legacy `sinum` label for compatibility; the internal mapper now reads the
  options directly.
- Phase 2 moved label/room changes into the integration lifecycle.
- Introduce a shared bridge config model:
  - label name (default `sinumbridge`, legacy `sinum` accepted),
  - target room fallback,
  - send/receive direction,
  - exclusions.
- Replace hard-coded `sinum`/LAB IDs in `map_z2m.py` and deployment examples.
- Keep a compatibility mode for the current LAB so existing mappings continue
  to work until migration is complete.

### Phase 2 — integration-owned bridge (done)

- Integration options and diagnostic config sensor are implemented.
- The bridge event loop is native async code in `bridge.py`: HA state events,
  Sinum STOMP/SockJS events, REST commands and reconciliation all run in the
  Home Assistant event loop.
- Existing 97 mappings were imported from `mapping.json` into HA storage.
- Bridge start/stop is tied to config-entry setup/unload and options reload.
- External systemd services are no longer required for normal operation.
- Remaining hardening: tests for selection/mapping and long-run reconnect
  scenarios; optional bridge service for manual remap.

### Phase 3 — module and protocol expansion (in progress)

- Custom device modules are now exposed in HA: relay → `switch`, dimmer/RGB →
  `light`, temperature/humidity/battery/analog/energy/water/gas/heat meters →
  `sensor`, opening/motion/flood/smoke/two-state → `binary_sensor`.
- Bridge-owned modules (`custom_device_id` whose parent has
  `integration_uid: z2m-bridge`) are filtered out.
- AC modules are now exposed as HA `climate` (modes, target, fan) and heat
  pumps as read-only sensors/binary sensors (1.5.0).
- The real production salon AC is a Midea device in the production HA
  (`climate.example_air_conditioner`), **not** a Sinum cloud device.
  The LAB AC module is only a simulator; controlling the physical AC from
  Sinum requires a remote-HA proxy/bridge or adding the Midea integration to
  the target HA.
- Heat-pump modules are bridged (`variant: heat_pump`) from a HA climate to a
  Sinum heat_pump module (enabled/target), and Sinum maintenance status is
  exposed as a HA binary sensor (1.6.0).
- Remaining: valve/radiator actuators, module commands for blind controllers,
  and marketplace-ready export/import tests.
- Decide whether to use the official Sinum MQTT/Lua path or cloud REST/WS.

### Phase 4 — tests and release

- `tests/test_api.py` covers request serialization, `429`/`5xx` retries and
  `404` handling; the CI `tests` job runs pytest on every push.
- Still to add: selection/mapping and echo-suppression tests, plus a repeatable
  LAB smoke test (API + Playwright + physical verification).
- Releases up to `v1.6.0` are published on GitHub; HACS uses the manifest
  version and matching tag.
- Next: tests for mapping/echo/momentary/heat-pump, and a repeated LAB smoke
  test.

## Safety rules

- Do not touch Sinum devices outside LAB until the target selection is
  configured.
- Write-back can physically operate a colleague’s hardware. Test only with
  explicit approval and restore state afterwards.
- Never commit secrets, tokens, private IP credentials or mapping data that
  identifies a private installation without review.
- Keep `DOSTEPY.md` and the bridge env file at mode 600 and outside git.

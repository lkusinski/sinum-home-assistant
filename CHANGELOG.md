# Changelog

All notable changes to this project will be documented in this file.

## 1.30.0 — 2026-12-10

- Firmware update entities now expose the real install action for SBUS, SLink
  and system modules via the local API. WTP keeps a clear app-only error
  because the local API has no WTP update endpoint.
- Added `docs/DIAGNOSTICS-AUDIT.md`: signal/battery/software-version coverage
  and update availability audit on the lab.
- Update install validated against a mock hub (payload + `in_progress`).
- 44 tests; CI green.

## 1.29.0 — 2026-12-10

- Add Modbus car-charger controls: current limit (A), charge time left and
  postpone time (hours), and start/stop charging.
- Immediate coordinator refresh after Modbus commands.
- Validated against an isolated mock hub; real lab remained at 0 unavailable.
- 44 tests; CI green.

## 1.28.0 — 2026-12-10

- Add read-only Modbus coverage: temperature sensors, energy meters, inverters,
  batteries and car-charger energy/current-limit sensors.
- Validated against an isolated mock hub; real lab remained at 0 unavailable.
- 44 tests; CI green.

## 1.27.1 — 2026-12-10

- After a transport switch, the bridge now reconciles controllable mapped
  states from Sinum (relay/light/blind/gate/AC/heat pump), so a lost event in
  the bridge restart window does not leave stale HA state.
- 44 tests; CI green.

## 1.27.0 — 2026-12-10

- Add **automatic local/cloud transport mode** (`connection_mode: auto`):
  local is preferred, cloud is used when local fails, and a background probe
  returns to local when the hub is reachable again. Bridge and local event
  stream are restarted on transport changes.
- Add automatic onboarding/reconfigure step with both local and cloud
  credentials.
- Lab test: changed hub Wi-Fi IP `.241` → `.244`; HA switched to cloud with
  0 unavailable and bridge stream connected. Restored `.241`; auto-recovery
  returned to local. 44 tests; CI green.

## 1.26.0 — 2026-12-10

- Add LoRa coverage through the generic device loops: temperature and humidity
  sensors, opening sensors, battery and signal diagnostics. Existing LoRa
  smoke, flood, two-state input and relay devices are now fully exposed too.
- Validated against an isolated mock hub with seven LoRa devices; relay
  on/off and all sensor states verified. Mock removed; real lab remained at
  0 unavailable.
- 41 tests; CI green.

## 1.25.0 — 2026-12-10

- Add **`alarm_control_panel`** for Satel alarm zones: armed/disarmed/triggered
  state mapping and arm-away/arm-home/disarm commands with PIN code.
- Add **`fan`** for SBus and WTP fan coils: state/percentage read; SBus supports
  turn_on, turn_off and boost preset. WTP fan coils are exposed read-only.
- Validated end-to-end against an isolated mock hub with `alarm_zone` and
  `fan_coil` devices; real lab remained at 0 unavailable, bridge 7.
- 41 tests; CI green.

## 1.24.0 — 2026-12-10

- **Local bridge events**: the bridge now consumes the local hub WebSocket
  (`/api/v1/ws`) directly. Sinum→HA updates work for virtual relays, lights,
  blinds and existing custom-module handlers; relay/light/blind state is now
  kept in sync so a return to the previous HA state is not skipped.
- **Reconfigure flow**: change the transport (local/cloud), hub address or
  token from the integration UI without deleting the entry. Entity IDs,
  devices and bridge mappings are preserved; validated on the lab entry.
- Local bridge health now reports `last_sinum_event` for local WebSocket
  events. 41 tests; CI green.

## 1.23.0 — 2026-12-10

- **Local-first onboarding**: new installs default to a local connection
  (Ethernet or Wi-Fi), with the hub's local REST + WebSocket transport (~1 s
  updates). Cloud remains available as a fallback for remote hubs or when the
  local API is unavailable.
- New **Local — sign in** flow: Home Assistant logs in with a local hub account,
  creates an integration token named "Home Assistant", stores only that token,
  and cleans it up if the flow is aborted. Existing-token and cloud flows remain.
- Local connection mode is now the default for entries without an explicit
  mode; existing cloud entries are unchanged.
- 41 tests; local login/token creation and cleanup validated end-to-end on the
  lab hub.

## 1.22.1 — 2026-12-10

- Add Marketplace/hassfest `categories`: `hubs_protocols.building_automation`,
  `climate`, `lighting` — clears the HACS "manifest has no categories" note.

## 1.22.0 — 2026-12-09

- The bridge now prunes mappings when the selection label is removed from an
  entity or its device, deletes bridge-owned Sinum virtual devices
  (`integration_uid: z2m-bridge`) and persists the mapping. Removing and
  restoring the label on `switch.ac` returns 7→6→7 mappings on the lab.
- Correct brand logo dimensions (512×256, @2x 1024×512) to satisfy hassfest.

## 1.21.0 — 2026-12-09

- Expose physical WTP/SBUS **buttons** as Home Assistant `event` entities
  (`pressed` with `action` and `buttons_count` attributes), detected on
  coordinator/WebSocket updates.
- Switch native blind covers to the documented **POST commands**
  (`up`/`down`/`open`/`tilt`/`stop`) instead of property PATCHes, aligning with
  firmware 1.26 while remaining compatible with 1.24.
- Remove duplicate dark brand assets (hassfest annotation).

## 1.20.0 — 2026-12-09

- Add a `number` entity for custom-device **analog outputs** (`value`,
  min/max and unit from the module) using the `set_value` command.
- Add a **calibration button** for radiator actuators (WTP and custom modules).
- Verified on lab custom modules: analog value 42/80 and calibration command;
  cleanup after deleting the test devices.

## 1.19.0 — 2026-12-09

- Expose Sinum **virtual dimmer/RGB integrators** as `light` entities:
  on/off, brightness, and RGB/color temperature when the integrator advertises
  color support.
- Brightness is sent after color/temperature commands, matching the RGB module
  behavior. Verified on a lab dimmer integrator (80→40→70, module follows) and
  cleanup after deleting the integrator and its custom dimmer.

## 1.18.0 — 2026-12-09

- Expose Sinum **virtual relay integrators** as `switch` entities
  (turn_on/turn_off) and **virtual blind controller integrators** as `cover`
  entities (open/close/position/stop; tilt when advertised).
- Blind integrator position uses `last_set_target_opening`; commands use
  `open`/`down`/`stop`; attributes include action_in_progress and lift/tilt
  descriptions.
- Verified on the lab with a relay integrator (relays 17/18) and a blind
  integrator (WTP blind 4); cleanup after deleting both.

## 1.17.0 — 2026-12-09

- Expose Sinum **virtual gates** (`garage_gate`, `sliding_gate`, `swing_gate`)
  as Home Assistant `cover` entities with open/close/stop. Commands use
  `full_open`/`close` when a close-status sensor is associated, otherwise
  `full_move`; state maps to open/opening/closed/closing/no_move/moving.
- Attributes include stopped state, partial movement, operating logic and move
  durations.
- Verified on a temporary virtual gate associated with a spare relay and a
  two-state input; cleanup after deleting the gate.

## 1.16.0 — 2026-12-09

- Add **radiator actuator** support: a `number` entity for the writable
  `opening` value (0–100%) for native WTP actuators and custom-device
  `radiator_actuator` modules, with min/max, emergency opening, valve
  temperature, battery and signal attributes.
- Custom `radiator_actuator` modules now expose `opening` and
  `valve_temperature` sensors (when reported).
- Verified with a temporary custom radiator module; when the physical actuator
  is paired, the sensors/number appear automatically.

## 1.15.0 — 2026-12-09

- Expose Sinum **virtual wickets** as Home Assistant `lock` entities:
  `lock`/`unlock` commands, `locked`/`closed`/`unlocked`/`open` state mapping,
  and `unlock_duration`/associations attributes.
- Remove stale `virtual_*` entities when a virtual device disappears; virtual
  device model/name now follows thermostat/gate/wicket.
- Verified on the lab with a virtual wicket (locked → unlocked → locked) and
  cleanup after deleting it.

## 1.14.3 — 2026-12-09

- For custom **RGB** modules, send the brightness command after color and
  temperature commands, so `set_color`/`set_temperature` cannot leave the
  light at the previous default brightness. Verified on the lab: 50% green →
  Sinum brightness 50; 40% red → 40.
- Verified custom **relay** modules as switches (on/off) and automatic cleanup
  after deleting the parent custom device.

## 1.14.2 — 2026-12-09

- Clean up stale Home Assistant entities and devices when a Sinum custom
  device module disappears (for example a test dimmer deleted from the hub):
  remove orphan `custom_module_*` entities and `custom_device_module_*`
  device-registry entries on setup/reload.
- Add regression coverage via the lab workflow; entity/device counts return to
  the expected set after deleting a test module.

## 1.14.1 — 2026-12-09

- Make the camera `stream_source` compatible with both Home Assistant variants:
  a property (older camera entity) and an async method (2026.12 WebRTC
  provider). This keeps camera entities working across Core versions.

## 1.14.0 — 2026-12-09

- Expose Sinum `video`/`ip_camera` devices as Home Assistant `camera`
  entities. Snapshots use `GET /devices/video/{id}/snapshot` (base64 JPEG
  payload); the stream source is built from `ip`/`port`/`url` for HA's stream
  component.
- Works for both cloud and local transports.
- Validated with a production Frigate camera added to the lab hub: the main
  HEVC stream snapshot failed on the hub, while the HEVC substream
  (`/kamera_230_sub`) works.
- Add pure camera helper tests (stream URL building and snapshot decoding).

## 1.13.1 — 2026-12-09

- Fix bridge light creation on local hubs: custom light devices now use
  `variant: generic` and normalize HA color modes (`rgbww`, `rgbw`, `hs`, `xy`,
  `rgb`) to Sinum `rgb`/`temperature`. This removes HTTP 422 errors for RGBWW
  lights.
- Accept `rgb_color` as both a list and a tuple (HA often stores it as a
  tuple), so HA→Sinum color updates work for those lights.
- Send brightness and color for an on light without comparing against a cached
  HA value, so the Sinum element converges even after a missed intermediate
  state.
- Use local WebSocket events to wake the bridge reconcile loop. Mapped devices
  now receive Sinum→HA changes in about a second instead of waiting for the
  60 s reconcile cycle.
- Coalesce reconcile requests and queue another pass when an event arrives
  during a running reconcile.
- Respect the relay/light echo windows in the reconcile loop so a local push
  reconcile cannot revert the bridge's own HA→Sinum writes.

## 1.13.0 — 2026-12-09

- Expose native Sinum **scenes** as Home Assistant `scene` entities. Activating
  a scene calls `POST /scenes/{id}/command/activate`; attributes include the
  Sinum id, type, room and enabled/banned state.
- Expose native Sinum **automations** as `switch` entities that enable or
  disable the automation (`enable`/`disable` commands) and report banned state,
  errors and maximum execution time.
- The local WebSocket stream now refreshes on scene/automation events in
  addition to device state changes.
- Diagnostics report scene and automation counts.

## 1.12.0 — 2026-12-09

- Add an opt-in **WTP diagnostics** option that exposes per-device
  **battery** and **signal** diagnostic sensors for WTP devices
  (battery-powered sensors, regulators and buttons). It is off by default to
  keep the entity list small; values remain available as attributes.
- Fix the `DeviceInfo['via_device_id']` deprecation warning by passing
  `via_device_id` when creating device info instead of assigning it afterwards
  (required before Home Assistant 2027.12).

## 1.11.0 — 2026-12-09

- Add native **cover** entities for Sinum `blind_controller` devices on WTP,
  SBUS and SLink buses: open, close, set position, stop and (when supported)
  tilt position. Position writes use `target_opening`/`target_tilt`; stop uses
  the device `stop` command. Attributes expose target/current values, covering
  type, control mode and motor timings.
- Add **local WebSocket push** for the local transport
  (`ws://<host>/api/v1/ws?access_token=...`). Device, scene and automation
  state changes trigger a debounced coordinator refresh, with exponential
  reconnect and a full refresh after reconnect. This removes the 30 s polling
  delay for local updates.
- Diagnostics expose the local event stream state, reconnect count and last
  event.
- Add local WebSocket URL tests.

## 1.10.0 — 2026-12-09

- Add a **local LAN transport** (`connection_mode: local`) alongside the
  existing Sinum cloud mode. The local client talks to
  `http://<hub>/api/v1` with a static integration token (raw `Authorization`
  header; `Bearer` also accepted), reuses the same normalized data model and
  endpoints, and keeps the cloud path as the default for existing entries.
- Config flow now starts with a connection mode choice (cloud/local); local
  asks for the hub address and an integration token. Reauth supports entering
  a new token for local entries.
- The bridge skips the cloud STOMP/SockJS stream for local entries and keeps
  HA→Sinum events plus periodic reconciliation; bridge health reports
  `stream_supported` and does not mark local mode as degraded for a missing
  stream.
- Diagnostics expose `connection_mode`/`host` and redact the local API token.
- Add unit tests for the local client (URL/header building, auth and
  not-supported handling).

## 1.9.1 — 2026-12-03

- Clamp heat-pump target temperatures to the module's reported minimum and
  maximum before PATCHing Sinum, preventing out-of-range 422 responses.
- Rate-limit repeated heat-pump update warnings to one per entity per five
  minutes and clear the limiter after a successful update.
- Bridge health now tracks `last_error_at` and `last_reconcile_success`,
  reports `degraded` for recent errors, and clears stale reconcile/stream
  errors after a successful operation.
- Fix blind-to-HA updates to use `current_position` when available instead of
  the requested target position.
- Add pure helper tests for temperature clamping, health error windows and
  cover position selection.

## 1.9.0 — 2026-11-19

- Add bidirectional **cover** support to the bridge. Roller blinds and shutters
  use a Sinum `blind_controller` Lua module (0–100%): HA writes
  `target_opening` and the device Lua mirrors it to `current_opening` and
  `status=online`; Sinum slider changes are pushed back to HA.
- Auto-create a blind custom device for `cover` entities selected by a device
  or entity label (`sinumbridge`, legacy `sinum` acceptance).
- Add explicit mapping for native Sinum `gate` devices (`garage_gate`,
  `sliding_gate`): HA open/close translates to `full_open`/`close`, and Sinum
  gate state updates the HA cover position. Tested with a virtual gate, relay
  and contact sensor.
- Add pure `cover_utils` helpers and unit tests (position normalization, gate
  commands/state, blind Lua snippet).
- Re-test Sinum cameras through the cloud: ONVIF discovery works, but the
  target Frigate stream is not visible/ONVIF and generic video parents are
  still rejected (`422 Device not found`). Documentation updated.

## 1.8.0 — 2026-11-19

- Add a diagnostic **Bridge health** sensor (`ok`/`degraded`/`disabled`) with
  mapping count, variant counts, offline entities, stream state, last HA/Sinum
  event, last reconcile, connect attempts and last error.
- Include the bridge health snapshot in config-entry diagnostics.
- Anonymize the public documentation and the legacy `bridge/mapping.json`
  example (no private installation names, addresses or entity IDs).

## 1.7.0 — 2026-11-19

- Add Energy Center sensors: PV/grid/building/battery power, battery SOC and
  status, consumption/production today and total, grid export, storage
  charged/discharged today, and an energy currency diagnostic. Data is read
  from `/energy-center/*` and refreshed at most once per minute.
- Handle `available: false` as unknown instead of zero, so the HA Energy
  dashboard does not record fake values.
- Refresh the integration brand assets with the current square logo, @2x and
  dark variants.

## 1.6.0 — 2026-11-19

- Add a Sinum maintenance sensor. The coordinator reads
  `/maintenance-manager/status` and exposes a `binary_sensor` (`Prace
  serwisowe`) that is on for `SCHEDULED`/`UNDERWAY`, with status, start, end
  and message attributes.
- Add a `heat_pump` bridge variant for custom device modules. A HA climate
  entity is mirrored to a Sinum heat-pump module (`enabled`, target
  temperature) with echo suppression and reconciliation; Sinum changes call
  `climate.set_hvac_mode`/`set_temperature` back on HA.
- Read-only module update status is kept out of automatic updates; module
  update endpoints are documented for a later explicit action.

## 1.5.3 — 2026-11-19

- Synchronize air-conditioner fan speed between the HA climate entity and the
  Sinum AC module. `auto`/`silent`/`full` are mapped to the module's
  `automatic`/`low`/`high` fan set.

## 1.5.2 — 2026-11-19

- Stop blocking new Sinum user commands with the 15 s recent-event window.
  HA→Sinum echo suppression stays in place, while relay, light and AC use a
  short per-device echo window. Turning a relay off shortly after turning it
  on from Sinum is no longer ignored.

## 1.5.1 — 2026-11-19

- Follow Sinum room changes in Home Assistant: when a device moves between
  Sinum rooms, its HA area is updated even if it already had an area. Manual
  HA-only areas are preserved (only areas matching Sinum room names are
  overwritten).
- Look up devices by their Sinum identifier without requiring the device to be
  linked in the config-entry column; the integration-created devices are
  otherwise found by the stable `sinum_home_assistant` identifier.
- This makes moving the LAB AC and heat-pump modules from LAB Wirtualne to
  LAB visible in the HA area assignment, without recreating entities.

## 1.5.0 — 2026-11-18

- Expose Sinum `air_conditioner` custom device modules as Home Assistant
  `climate` entities: hvac modes (off/auto/cool/heat/fan/dry), target
  temperature, fan modes, current temperature when the module reports it, and
  hvac action.
- Expose `heat_pump` modules read-only: target indoor temperature, thermal
  demand, target temperature mode, enabled and electric-heater binary sensors.
  No heat-pump commands are sent.
- The LAB AC module is now controlled natively; remove it from the bridge
  mapping to avoid two controllers for the same module.

## 1.4.2 — 2026-11-18

- Remove stale Home Assistant devices left behind for bridge-owned or legacy
  virtual Sinum devices. Devices without entities that are not part of the
  current filtered virtual set are deleted from the device registry on setup.
- Move dimmer/RGB light entities onto the shared `custom_device_module_*`
  device, so each module has one HA device instead of one for the light and a
  second for diagnostics. The old `custom_module_*` light devices are removed
  when empty.

## 1.4.1 — 2026-11-18

- Repair mojibake in the bridge mapping (names, units and texts). Values such
  as `ÃÂ°C` now become `°C`, `GaraÃÂ¼` becomes `Garaż`, and mixed strings with
  already-correct Polish characters are handled by repairing only the Latin-1
  runs.
- Refresh Sinum virtual device names from the current HA friendly name on each
  reconcile. Renamed devices (for example the old `PIR` now exposed as
  `Salon PIR`) update automatically without recreating the mapping.
- Resync temperature/humidity/contact text immediately after a unit or text
  repair, so the Sinum UI stops showing stale `Â°C` values.

## 1.4.0 — 2026-11-18

- Add custom device module support. Sinum Lua modules are now exposed in Home
  Assistant: relay modules as switches, dimmer/RGB modules as lights, and
  temperature/humidity/battery/analog/energy/water/gas/heat meter modules as
  sensors. Opening, motion, flood, smoke and two-state modules become binary
  sensors.
- Add a native `light` platform for dimmer and RGB custom modules.
- Modules whose parent custom device is bridge-owned
  (`integration_uid: z2m-bridge`) are skipped to avoid control loops. The
  parent room is inherited when the module has no room of its own.
- Add custom-module counts and types to diagnostics.

## 1.3.2 — 2026-11-17

- Propagate Home Assistant availability to Sinum. Bridge-created custom
  devices expose a `set_availability` Lua command; an `unavailable` or
  `unknown` HA entity sets the Sinum device status to `offline`, and a
  recovered entity sets it back to `online`.
- Sinum actions for an unavailable mapped entity are ignored, so pressing a
  powered-off Zigbee light or gate button no longer calls HA.
- New devices include the availability handler in their Lua. Existing devices
  get it lazily the first time their HA state becomes unavailable, without
  touching persistent plugs or lights that are online.

## 1.3.1 — 2026-11-17

- Serialize every Sinum cloud request per config entry. The coordinator, the
  bridge and entity actions share one client, and the cloud allows only one
  request in flight per device id. Concurrent polling produced repeated
  `HTTP 429: Device ... already has a request in flight` and dropped updates.
- Retry `HTTP 429` and transient `5xx` responses with exponential backoff;
  retry `401` once after a forced token refresh.
- Run the bridge event stream, reconciliation and initial sync as Home
  Assistant background tasks, so they no longer trigger "Setup timed out for
  bootstrap" warnings.
- Mark the coordinator area listener as a Home Assistant callback to keep
  task creation on the event loop.

## 1.3.0 — 2026-11-17

- Add a `momentary` bridge variant for garage gates and fences. Sinum shows a
  native `button` element (`pulse_button`) plus a `text` element
  (`contact_state`) instead of a raw relay switch. Pressing the button calls
  the configured HA action (`script.*`, `input_button.*`, `cover.*`),
  never the physical relay directly.
- Watch the mapped contact sensor (with optional `state_invert`) and show
  open/closed state in Sinum. Entries without a sensor show `Brak czujnika`.
- Add a 3 s watchdog that forces the underlying HA switch off if a pulse
  remains on, plus a 1 s debounce against duplicate button events.
- Persistent devices (plugs, chargers, lights) remain `relay` and keep the
  1.2.4 echo suppression.

## 1.2.4 — 2026-11-17

- Suppress stale Sinum relay echoes after a Home Assistant → Sinum relay
  write (3 s window). Momentary garage/gate relays were being retriggered by an
  asynchronous echo of the previous ON, which arrived after HA had already
  returned the relay to OFF. This caused an unintended second impulse.

## 1.2.3 — 2026-11-13

- Document camera verification for target instance (`camera.example_camera`): snapshot
  640×360, HEVC RTSP 2560×1920/15 fps, and a successful 5-second HA recording.
- Document that the Sinum cloud has no visible video devices and the local API
  video endpoints are unreachable from the current network.
- Correct the local API reachability notes.

## 1.2.2 — 2026-11-12

- Add config-entry diagnostics with redacted credentials, coordinator counts,
  bridge status and mapping count.
- Fix the Home Assistant stop listener to run as an async callback, avoiding
  cross-thread task creation and shutdown warnings.
- Add local Sinum API research (`docs/API-LOCAL.md`) and source review notes
  (`docs/SOURCES.md`), including the official API/OpenAPI and MCP resources.
- No change to cloud behaviour; local transport remains a documented roadmap
  until a reachable hub can be validated.

## 1.2.1 — 2026-11-12

- Cancel bridge tasks cleanly on Home Assistant shutdown to avoid delayed
  shutdown warnings.
- Persist mapping reloads back into HA storage, so a changed mapping file is not
  lost after restart.
- Skip disabled and hidden entities in the internal mapper.
- Sync the Sinum relay state after a Sinum-originated HA command.
- Accept binary WebSocket frames from the Sinum event stream.
- Tidy the bridge payload helper name and update the repository description.

## 1.2.0 — 2026-11-12

- Move the HA/Z2M bridge into the integration lifecycle as native async code.
- Add an internal label/room mapper and bridge event processing; existing
  external systemd workers are no longer required for normal operation.
- Keep the existing `bridge/mapping.json` mapping as an import source for the
  first start; mappings are then persisted in HA storage.
- Support the same LAB variants: relays, lights (`color_picker`), contacts,
  temperature/humidity, analog values, energy, battery and the AC module.
- Add bridge start/stop handling on config-entry unload and options reload.

## 1.1.11 — 2026-11-12

- Add integration options for the optional HA/Z2M bridge: enable, selection
  label (`sinumbridge` by default, legacy `sinum` accepted), and target Sinum
  room.
- Publish a diagnostic bridge configuration sensor consumed by the external
  bridge mapper.
- Document config schema and the project refactor state.

## 1.1.10 — 2026-11-11

- Add `sinum_home_assistant.refresh` service to force an immediate coordinator
  refresh. The Z2M event worker calls it on non-bridge virtual device changes,
  so virtual thermostats and other native Sinum devices update in HA without
  waiting for the 30 s poll.

## 1.1.9 — 2026-11-11

- Ignore virtual custom devices marked with `integration_uid: z2m-bridge` so the
  Z2M bridge test/lab devices are not imported back into Home Assistant.
- Prevent duplicate entities and feedback loops between the integration and the
  bridge-owned Sinum devices.

## 1.1.8 — 2026-11-11

- Do not create generic online/problem entities for virtual custom devices.
- Remove stale virtual connectivity entities during setup.
- Support full light control in the separate Z2M bridge via color_picker
  elements (on/off, brightness, RGB, color temperature).

## 1.1.7 — 2026-11-11

- Add `services.yaml` for `set_virtual_temperature` so hassfest accepts the
  integration and Home Assistant loads the service description.

## 1.1.6 — 2026-11-11

- Support virtual custom `temperature_sensor` devices created in Sinum.
- Add `sinum_home_assistant.set_virtual_temperature` service for pushing values
  from Home Assistant into a Sinum virtual temperature sensor.
- Keep dynamically created virtual sensors available even when Sinum reports
  their status as `unknown`.
- Document service and automation examples.

## 1.1.5 — 2026-11-10

- Reassign areas after newly discovered devices appear, not only during the
  initial setup. This fixes missing area assignment for devices added later.
- Keeps new child sensors attached to their Sinum room after automatic reload.

## 1.1.4 — 2026-11-09

- Expose relay diagnostics on climate entities: relay IDs, current states and
  seconds since last change as attributes.
- Expose relay last-change age and Sinum labels on free relay switches.
- This makes managed relay behavior observable without adding extra entities.

## 1.1.3 — 2026-11-08

- Retry transient cloud/DNS failures before marking the coordinator update failed.
- Reduces availability gaps caused by short Sinum cloud or resolver outages.

## 1.1.2 — 2026-11-06

- Remove redundant relay-state entities for thermostat-managed relays.
- Remove duplicated per-child radio signal/battery entities; parent signal and
  battery are available as attributes on the parent connectivity entity.
- Remove duplicated virtual thermostat temperature/humidity entities.
- Remove empty system-module network entities for fields not reported by hardware.
- Keep schedule fallback and associated-device details as attributes instead of
  separate entities.
- Entity count reduced from 278 to 182 without losing control or measurement data.

## 1.1.1 — 2026-11-06

- Automatically reload the config entry when new devices, parents or schedules appear.
- Keep entity creation up to date without a manual restart after extending the Sinum system.

## 1.1.0 — 2026-11-06

- Thermal schedule entities: current/fallback target, associated devices and activity.
- Schedules option and dedicated coordinator polling.
- Pressure, CO2, IAQ, particulate matter, illuminance, smoke, flood, motion,
  two-state input, radiator actuator, throttle, energy meter, IR heater and
  blind controller support for WTP devices.
- Generic read-only support for remaining Sinum buses and parent devices.
- Automatic cleanup of optional schedule/weather/system-module entities.

## 1.0.5 — 2026-11-06

- Polish-first README and repository description.
- New brand icon combining the Sinum house with Home Assistant network nodes.
- Refreshed logo, banner and dashboard preview.

## 1.0.4 — 2026-11-06

- Expose thermostat-managed relays as read-only state sensors instead of switches.
- Remove stale entities when weather or system modules are disabled.
- Remove legacy managed-relay switch entities during upgrade.
- Detect managed relays from both labels and virtual supervisors.

## 1.0.3 — 2026-11-06

- Use day/night-aware conditions in hourly forecasts.
- Keep controller and module connectivity sensors available while offline.
- Preserve a valid zero solar irradiance value.
- Avoid string `"None"` for missing sunrise/sunset attributes.
- Strip trailing whitespace from generated device names.
- Do not create system-module parent devices when that option is disabled.
- Clarify that firmware installation is performed in the Sinum app.

## 1.0.2 — 2026-11-06

- Clarify the copyright and trademark notice.

## 1.0.1 — 2026-11-06

- Use the product name for newly created config entries.
- Add lint validation to CI.

## 1.0.0 — 2026-11-05

First public release.

- Native Home Assistant integration for Sinum cloud accounts.
- Climate entities for thermostats and WTP temperature regulators.
- Weather entity with hourly and daily forecasts.
- Relay switches and firmware update entities.
- Room-to-area mapping and parent/child device hierarchy.
- Config flow, reauthentication and options flow.
- Diagnostics for battery, signal, network and system modules.

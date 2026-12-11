# Camera test — target HA and Sinum

Tested 2026-11-13 (Europe/Warsaw) on the target Home Assistant instance.

## Target HA generic camera

Entity: `camera.example_camera` (`Example Camera`).

| Check | Result |
|---|---|
| HA state | `idle`, `supported_features=2` (stream) |
| HA snapshot proxy `/api/camera_proxy/...` | HTTP 200, `image/jpeg`, 640×360 |
| Direct Frigate snapshot `http://frigate.local:5000/api/<camera>/latest.jpg` | HTTP 200, `image/jpeg`, 640×360 |
| RTSP from the test host | HEVC 2560×1920 @ 15 fps + AAC |
| RTSP from the HA container | HEVC 2560×1920 + AAC |
| `camera.record` 5 s | HTTP 200, MP4, duration 5.65 s |

The test recording was written to `/config/www` only for verification and then
removed.

`camera.stream` is not a valid service in this Home Assistant build; HA exposes
`camera.play_stream` (requires a media player) and `camera.record`. The RTSP
source and HA recording path are healthy.

## Sinum camera state

| Check | Result |
|---|---|
| Cloud `/proxy/devices/video` | `{"data":[]}` |
| Cloud `/proxy/parent-devices/video` | `{"data":[]}` |
| Central info labels | includes `video` |
| Local API `<hub-LAN-IP>` | TCP 80/443/8080/8000 closed from the test host; local API unreachable |
| Previous virtual RTSP camera test | failed with `422 NvrDeviceNotFound` (cloud limitation) |

The Sinum hub reports video capability, but there is no configured video device
visible through the cloud proxy. The local video endpoints
(`/api/v1/devices/video/{id}/snapshot` and `/stream`) cannot be tested until the
hub's local API is reachable.

## Cloud API video-parent probe

The cloud proxy exposes `POST /proxy/parent-devices/video`, but it is not a
generic RTSP/ONVIF camera endpoint:

- `type: "nvr"` requires `driver` and `user`; the allowed `driver` value is
  `p6s` (P6S-compatible NVR).
- `type: "generic"` and `type: "video_server"` return `422 NvrDeviceNotFound`
  (`id 13293`) even with a valid RTSP URL and reachable host.
- The official Sinum documentation requires the camera and the central unit to
  be in the same subnet and to support ONVIF. The test hub LAN contains a
  Hikvision device, but it is not reachable as an ONVIF camera (see the re-test
  below); the target Frigate stream is not on that LAN at all.

A P6S NVR is not present in this environment, so the cloud path cannot create
a Frigate camera. The local UI/API is the supported route for a normal RTSP or
ONVIF camera, but it is unreachable from the current test networks.

## Re-test — 2026-11-19

The cloud proxy now exposes the ONVIF discovery and probe helpers, so the video
path was checked again without changing the hub configuration.

| Check | Result |
|---|---|
| `GET /proxy/devices/video` | `{"data":[]}` |
| `GET /proxy/parent-devices/video` | `{"data":[]}` |
| `GET /proxy/devices/video/onvif/discover` | 29 devices in the hub LAN |
| Target camera `192.168.1.104` (Frigate) in discovery | No |
| Hikvision device `192.168.1.68` in discovery | Present, `is_onvif: false` |
| `POST /proxy/devices/video/onvif/probe` on `192.168.1.68` | `camera is not available ... or it does not support ONVIF` |
| `POST /proxy/parent-devices/video` with `type: generic` and the Frigate RTSP URL | `422` — `{"message":{"id":13293,"text":"Device not found"}}` |

The hub can see many LAN devices, but the target Frigate/go2rtc stream is not an
ONVIF camera and is not present in the discovery result. The generic video
parent endpoint is still rejected by the cloud, so there is no change to the
conclusion: a virtual camera from Home Assistant cannot be added through this
cloud API. The practical path remains a real ONVIF camera on the hub LAN (with
credentials) or a supported P6S-compatible NVR.

## Re-test — 2026-12-09 (local API + camera platform)

The local API became reachable from a dedicated lab Home Assistant on the same
LAN as a Sinum service-case hub. A production Frigate camera was added to the
hub for a read-only test (no other home devices).

| Check | Result |
|---|---|
| `POST /api/v1/parent-devices/video` (`video_type: rtsp`, `url: /kamera_230_sub`, `port: 8554`) | HTTP 200; video id 1, parent id 1, status `online` |
| `url` field format | **path** only (e.g. `/kamera_230_sub`); a full `rtsp://...` is rejected (422) |
| `GET /api/v1/devices/video/1/snapshot` (main HEVC 2560×1920) | HTTP 500 (`exit status 1`) |
| `GET /api/v1/devices/video/1/snapshot` (substream HEVC 640×360) | HTTP 200, base64 JPEG |
| `GET /api/v1/devices/video/onvif/discover` | 37 LAN devices, **0 ONVIF** |
| Integration 1.14.0 `camera.kamera_230_prod` snapshot | HTTP 200, `image/jpeg` |
| Integration 1.14.0 `camera/stream` (HLS) | HTTP 200, `master_playlist.m3u8` |
| Generic Camera `camera.kamera_230_frigate` (direct Frigate) | snapshot 200, HLS 200 |

The main HEVC stream snapshot failed on the hub, while the HEVC substream works.
The integration now exposes Sinum `video`/`ip_camera` devices as HA `camera`
entities (base64 snapshot + RTSP `stream_source`).

## Conclusion

- The target HA camera (Frigate snapshot + RTSP) works correctly and is safe for
  read-only use.
- The camera cannot be imported into Sinum through the **cloud** API.
- Over the **local** API, a generic RTSP video parent can be added with
  `video_type: rtsp` and a path (`url`); integration 1.14.0 exposes it as a HA
  `camera` (snapshot + RTSP/HLS). This was validated with a production Frigate
  camera on a lab hub (substream works; main HEVC snapshot fails).
- Cloud remains limited to ONVIF/P6S paths; local REST is the practical route
  for a normal RTSP camera.

## Re-test — 2026-12-11 (source unavailable)

The Sinum video parent still reports `online`, but the upstream source was
unavailable during the final lab smoke test:

| Check | Result |
|---|---|
| HA `camera.kamera_230_prod` snapshot | **HTTP 500** |
| `GET /api/v1/devices/video/1/snapshot` | HTTP 200 but only 55 B (error payload) |
| `ffprobe rtsp://192.168.1.104:8554/kamera_230_sub` | **RTSP 404 Not Found** |

This was an upstream Frigate/camera path issue, not a regression in the Sinum
integration. At 12:30 CET the source recovered:

| Check | Result |
|---|---|
| RTSP `kamera_230_sub` | HEVC 640×360, reachable |
| Central `/devices/video/1/snapshot` | HTTP 200, ~76 KB JPEG |
| HA `camera.kamera_230_prod` snapshot | HTTP 200, ~58 KB JPEG |

The central uses the sub-stream; the main HEVC 2560×1920 can still fail snapshot
with 500.

### Verification 2026-12-11 — local + cloud + HA

The camera was moved to the lab `TEST` room (`room_id=4`) and verified:

| Path | Result |
|---|---|
| Central snapshot (`/devices/video/1/snapshot`) | HTTP 200, ~78 KB JSON/base64 |
| Sinum Cloud snapshot (`/proxy/devices/video/1/snapshot`) | HTTP 200, ~78.5 KB JSON/base64 |
| HA `camera.kamera_230_prod` proxy | HTTP 200 JPEG 640×360, ~58 KB |
| Direct Joolink RTSP `192.168.1.230:554/live/ch00_1` | HEVC 640×360 |

The central currently uses Frigate (`192.168.1.104:8554/kamera_230_sub`); direct
Joolink RTSP is also available if the Frigate hop is removed.


### Direct Joolink configuration — 2026-12-11

The lab hub was switched from Frigate to the camera directly:

| Field | Value |
|---|---|
| Manufacturer/model | Jooan/Joolink JA-Q7GS |
| Address | `192.168.1.230` |
| RTSP port | `554` |
| Sub-stream path | `/live/ch00_1` (HEVC 640×360) |
| Main-stream path | `/live/ch00_0` (HEVC 2560×1920) |
| Login/password | `admin` / empty |

Verified after the switch: central snapshot 200 (JSON/base64 640×360), Sinum
Cloud snapshot 200, HA `camera.kamera_230_prod` 200 JPEG 640×360. Frigate is no
longer in the camera chain for Sinum (HA's Generic Camera can still use Frigate).

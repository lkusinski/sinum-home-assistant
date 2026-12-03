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

## Conclusion

- The target HA camera (Frigate snapshot + RTSP) works correctly and is safe for
  read-only use.
- The camera cannot be imported into Sinum through the current cloud API.
- Adding a Sinum camera entity would require either:
  1. a reachable local API and a configured hub video device, or
  2. a supported RTSP/NVR path on the hub (not a generic virtual camera).
- The existing target HA camera should remain the primary HA camera.

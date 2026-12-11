# Dokumentacja Sinum Home Assistant

Aktualna wersja: **1.30.0**. Główna strona projektu: [README](../README.md).

## Start

| Dokument | Kiedy |
|---|---|
| [INSTALL](INSTALL.md) | pierwsza instalacja i onboarding |
| [CONFIGURATION](CONFIGURATION.md) | tryby local/auto/cloud, opcje, reauth, reconfigure |
| [ENTITIES](ENTITIES.md) | platformy, encje i atrybuty |
| [SERVICES](SERVICES.md) | usługi Home Assistant |
| [TROUBLESHOOTING](TROUBLESHOOTING.md) | typowe problemy |

## Transport i API

| Dokument | Zawartość |
|---|---|
| [API-LOCAL](API-LOCAL.md) | lokalne API, tokeny, WebSocket, ograniczenia |
| [CAMERA](CAMERA.md) | kamery, snapshot/RTSP, ograniczenia kodeków |
| [ENERGY-CENTER](ENERGY-CENTER.md) | Energy Center |
| [DIAGNOSTICS-AUDIT](DIAGNOSTICS-AUDIT.md) | zasięg, bateria, software, update |

## Most i integracje urządzeń

| Dokument | Zawartość |
|---|---|
| [BRIDGE-Z2M](BRIDGE-Z2M.md) | most HA/Z2M ↔ Sinum |
| [LABELS](LABELS.md) | etykiety i wybór encji |
| [SINUM-LUA-MODULES](SINUM-LUA-MODULES.md) | moduły Lua i urządzenia wirtualne |

## Rozwój i historia

| Dokument | Zawartość |
|---|---|
| [DEVELOPMENT](DEVELOPMENT.md) | środowisko, testy, zasady |
| [PROJECT-STATE](PROJECT-STATE.md) | aktualny stan techniczny i plan |
| [SOURCES](SOURCES.md) | oficjalne źródła i projekty pokrewne |
| [RUNTIME-REVIEW-2026-12-03](RUNTIME-REVIEW-2026-12-03.md) | historyczny przegląd runtime B7 |
| [CHANGELOG](../CHANGELOG.md) | historia wydań |
| [LICENSE](../LICENSE), [PRIVACY](PRIVACY.md) | licencja i prywatność |

## Skróty

- **Local** — HA łączy się bezpośrednio z centralą (LAN/Wi-Fi).
- **Cloud** — HA łączy się z Sinum Cloud.
- **Auto** — local-first, cloud fallback, automatyczny powrót do local.

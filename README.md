# Sinum Home Assistant

<p align="center">
  <img src="assets/banner.png" alt="Sinum Home Assistant Banner" width="800">
</p>

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-18BCEE.svg)](https://www.home-assistant.io)
[![Release](https://img.shields.io/github/v/release/lkusinski/sinum-home-assistant)](https://github.com/lkusinski/sinum-home-assistant/releases)
[![Validate](https://github.com/lkusinski/sinum-home-assistant/actions/workflows/validate.yml/badge.svg)](https://github.com/lkusinski/sinum-home-assistant/actions/workflows/validate.yml)
[![License: Source--Available](https://img.shields.io/badge/License-Source--Available-blue.svg)](LICENSE)

**Sinum Home Assistant** to niezależna integracja Home Assistant dla central i automatyki **Sinum** firmy **TECH Sterowniki**. Łączy się **najpierw lokalnie** (LAN/Wi-Fi, REST + WebSocket, aktualizacje ~1 s), a **Sinum Cloud** traktuje jako fallback. Tryb **auto** sam przełącza local → cloud przy awarii i wraca do local po odzyskaniu centrali.

Integracja mapuje pokoje Sinum 1:1 na obszary HA, tworzy natywne encje klimatu, rolet, przekaźników, kamer, scen, automacji, alarmu, fan coili, LoRa/Modbus i diagnostyki oraz zawiera dwukierunkowy most **Home Assistant / Zigbee2MQTT ↔ Sinum**.

> **Status:** `1.30.0` · CI zielone · 44 testy · aktywne stanowisko lab `sinum_lite` (150 encji / 52 urządzenia, 0 unavailable, most 7 mapowań).

---

## Spis treści

- [Najważniejsze funkcje](#najważniejsze-funkcje)
- [Status i zakres testów](#status-i-zakres-testów)
- [Instalacja](#instalacja)
- [Konfiguracja](#konfiguracja)
- [Platformy i encje](#platformy-i-encje)
- [Most HA / Z2M ↔ Sinum](#most-ha--z2m--sinum)
- [Diagnostyka i aktualizacje](#diagnostyka-i-aktualizacje)
- [Znane ograniczenia](#znane-ograniczenia)
- [Dokumentacja](#dokumentacja)
- [Rozwój i testy](#rozwój-i-testy)
- [Licencja](#licencja)
- [English](#english)

---

## Najważniejsze funkcje

- **Local-first + cloud fallback + auto failover** — domyślnie lokalne API centrali; chmura jako świadomy fallback; tryb `auto` przełącza transport i restartuje most/stream.
- **Szybki push** — lokalny WebSocket `/api/v1/ws`; zdarzenia device/scene/automation oraz most Sinum→HA w ~1 s.
- **Klimat i ogrzewanie** — termostaty pokojowe, regulatory WTP, harmonogramy, siłowniki grzejnikowe (`radiator_actuator`).
- **Rolety, bramy i furtki** — `blind_controller`, wirtualne bramy `gate`, furtki `wicket` jako `lock`, tilt/stop/pozycja.
- **Alarm i fan coil** — `alarm_control_panel` (strefy Satel, PIN) oraz `fan` (SBus/WTP; WTP read-only).
- **LoRa i Modbus** — sensory, kontaktrony, przekaźniki LoRa; Modbus: temperatura, energia/PV, bateria, ładowarka i sterowanie ładowarką.
- **Kamery** — encje `camera` dla urządzeń `video`/`ip_camera` (snapshot + RTSP), z ograniczeniami źródła opisanymi niżej.
- **Most dwukierunkowy `SinumBridge`** — światła, rolety, kontaktrony, bramy, czujniki i AC; etykieta `sinumbridge` (legacy `sinum`), tłumienie echa, lifecycle mapowań.
- **Diagnostyka i aktualizacje** — zasięg, bateria, wersje softu; `update` z realną instalacją dla SBUS/SLink/system modules.
- **Bezpieczne dane** — hasło używane jednorazowo; zapisywany jest token/refresh token, który można unieważnić.

---

## Status i zakres testów

| Obszar | Stan |
|---|---|
| Wersja | **1.30.0** |
| CI | lint, tests, hassfest, HACS — zielone |
| Testy | **44** |
| Lab | realna `sinum_lite`, **150 encji / 52 urządzenia**, 0 unavailable, most **7 mapowań** |
| Transport | auto-local sprawdzony na żywym przełączeniu IP i restarcie HA/centrali |
| Fizyczny sprzęt | siłownik G-X sparowany; testy 40/20/1% i kalibracja |
| Mock | alarm/fan, LoRa, Modbus, update install — bez fizycznego sprzętu |
| Kamera | działa po odzyskaniu źródła Frigate: sub-stream 640×360, snapshot HA 200; główny HEVC może dawać 500 |

Szczegóły: [PROJECT-STATE](docs/PROJECT-STATE.md), [DIAGNOSTICS-AUDIT](docs/DIAGNOSTICS-AUDIT.md), [CHANGELOG](CHANGELOG.md).

---

## Instalacja

### HACS (zalecane)

1. **HACS → Integracje → ⋯ → Niestandardowe repozytoria**.
2. Dodaj `https://github.com/lkusinski/sinum-home-assistant` jako **Integration**.
3. Zainstaluj **Sinum Home Assistant** i zrestartuj Home Assistant.
4. **Ustawienia → Urządzenia i usługi → Dodaj integrację → Sinum Home Assistant**.

[![Otwórz w HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=lkusinski&repository=sinum-home-assistant&category=integration)

### Ręcznie

1. Pobierz najnowsze [Release](https://github.com/lkusinski/sinum-home-assistant/releases).
2. Skopiuj `custom_components/sinum_home_assistant` do `config/custom_components/`.
3. Zrestartuj HA i dodaj integrację w UI.

Wymagania: **Home Assistant 2026.11+** oraz centrala Sinum z dostępnym lokalnym API lub kontem Sinum Cloud.

---

## Konfiguracja

W kreatorze wybierz tryb połączenia:

| Tryb | Kiedy | Dane |
|---|---|---|
| **Lokalnie — zaloguj się (zalecane)** | HA i centrala w tej samej sieci | adres centrali + lokalny użytkownik/hasło; HA tworzy token „Home Assistant” |
| **Lokalnie — istniejący token** | masz już token integracji | adres centrali + token z UI centrali |
| **Automatycznie (local → cloud → local)** | chcesz odporności na awarię local | dane lokalne **i** chmurowe; preferencja local, fallback cloud, powrót local |
| **Chmura Sinum** | centrala zdalna / brak lokalnego API | e-mail, hasło, cloud device ID (`uid`) |

**Ethernet czy Wi-Fi?** To nie są osobne tryby integracji. HA łączy się z lokalnym adresem centrali, a centrala wybiera interfejs sieciowy. Wybór local/cloud/auto dotyczy transportu HA ↔ Sinum, nie kabla.

### Opcje

**Ustawienia → Urządzenia i usługi → Sinum Home Assistant → Konfiguruj**:

| Opcja | Domyślnie | Opis |
|---|---:|---|
| Interwał odświeżania | 30 s | Pełny cykl; lokalny WebSocket przyspiesza do ~1 s |
| Pogoda | on | Encja `weather` i sensory pogodowe |
| Moduły systemowe | on | Transceivery, extendery i diagnostyka |
| Harmonogramy | on | Encje harmonogramów i aktywności |
| Most do Sinum | on | Uruchamia `SinumBridge` |
| Etykieta mostu | `sinumbridge` | Etykieta HA wybierająca encje/urządzenia (legacy `sinum`) |
| Pokój mostu | `0` | Docelowy pokój Sinum dla nowych urządzeń wirtualnych |

**Reconfigure** pozwala zmienić tryb, adres lub token bez usuwania wpisu i utraty historii encji. Szczegóły: [CONFIGURATION](docs/CONFIGURATION.md).

---

## Platformy i encje

| Platforma | Zakres |
|---|---|
| `alarm_control_panel` | strefy Satel: armed/disarmed/triggered, arm/disarm z PIN |
| `fan` | fan coile SBus/WTP; SBus on/off/boost, WTP read-only |
| `climate` | termostaty, regulatory WTP, AC modules |
| `cover` | rolety `blind_controller`, wirtualne bramy `gate` |
| `light` | moduły dimmer/RGB i integratory |
| `switch` | wolne przekaźniki, integratory, ładowarka Modbus, automacje |
| `sensor` | temperatura, wilgotność, bateria, sygnał, energia, PV, LoRa/Modbus |
| `binary_sensor` | kontaktrony, ruch, zalanie, dym, wejścia, status/problemy |
| `camera` | `video`/`ip_camera` (snapshot + RTSP) |
| `lock` | wirtualne furtki `wicket` |
| `number` | siłownik, analog output, Modbus (limit prądu/czas) |
| `button` | kalibracja siłownika |
| `event` | fizyczne przyciski WTP/SBUS |
| `scene` | sceny Sinum |
| `update` | wersje i aktualizacje (SBUS/SLink/system modules) |
| `weather` | bieżąca pogoda i prognozy |

Pełna lista i atrybuty: [ENTITIES](docs/ENTITIES.md).

---

## Most HA / Z2M ↔ Sinum

Most działa w integracji (bez zewnętrznych systemd workerów):

1. Oznacz encję lub urządzenie HA etykietą **`sinumbridge`** (legacy `sinum`).
2. Most utworzy w Sinum wirtualne urządzenie i uruchomi synchronizację.
3. Po zdjęciu etykiety mapowanie jest sprzątane, a urządzenia utworzone przez most (`integration_uid: z2m-bridge`) są usuwane.

Obsługiwane: światła RGB/Kelvin, rolety, kontaktrony, bramy impulsowe, czujniki temperatury/wilgotności, AC oraz lokalny/cloud WebSocket Sinum→HA. Szczegóły: [BRIDGE-Z2M](docs/BRIDGE-Z2M.md), [LABELS](docs/LABELS.md).

---

## Diagnostyka i aktualizacje

- **Zasięg i bateria**: encje tworzone tylko dla urządzeń, które faktycznie raportują te pola. WTP ma zasięg dla wszystkich urządzeń; SBUS/system modules nie raportują signal/battery.
- **Wersja softu**: `sw_version` urządzenia oraz `installed_version`/`latest_version` w `update`.
- **Aktualizacje**: SBUS, SLink i system modules mogą rozpocząć aktualizację z HA przez lokalne API. **WTP** wymaga aplikacji Sinum (brak endpointu lokalnego). Prawdziwego panelu SBUS nie aktualizowano bez zgody właściciela.
- **Audyt**: [DIAGNOSTICS-AUDIT](docs/DIAGNOSTICS-AUDIT.md).

---

## Znane ograniczenia

- **Aktualizacje WTP** — tylko aplikacja Sinum; HA pokazuje wersję, ale nie instaluje.
- **Kamera** — w labie działa sub-stream 640×360 (snapshot HA 200). Główny HEVC 2560×1920 może dawać snapshot 500; używaj sub-streamu. Źródło Frigate bywa chwilowo niedostępne.
- **Roleta FZ-02** — brak silnika w walizce; target/pozycja działają, `current_position` pozostaje 0.
- **Alarm, fan coil, OCPP, LoRa/Modbus/SLink/TECH fizycznie** — brak sprzętu; alarm/fan/LoRa/Modbus testowane na mockach.
- **Modbus** — odczyt + sterowanie ładowarką; pełne sterowanie falownikiem/baterią/heat pump wymaga sprzętu.
- **Fizyczny przycisk WTP/SBUS** — encje `event` istnieją; brak testu naciśnięcia przez użytkownika.
- **SBUS firmware update** — mechanizm gotowy i mock-tested; realnej aktualizacji nie wykonano.

---

## Dokumentacja

Indeks: [docs/README.md](docs/README.md).

| Dokument | Zawartość |
|---|---|
| [INSTALL](docs/INSTALL.md) | instalacja i pierwszy onboarding |
| [CONFIGURATION](docs/CONFIGURATION.md) | tryby, opcje, reauth, reconfigure |
| [ENTITIES](docs/ENTITIES.md) | platformy, encje, atrybuty |
| [SERVICES](docs/SERVICES.md) | usługi HA |
| [API-LOCAL](docs/API-LOCAL.md) | lokalne API, auth, WebSocket |
| [BRIDGE-Z2M](docs/BRIDGE-Z2M.md) | most HA/Z2M ↔ Sinum |
| [DIAGNOSTICS-AUDIT](docs/DIAGNOSTICS-AUDIT.md) | zasięg/bateria/software/update |
| [CAMERA](docs/CAMERA.md) | kamery i ograniczenia |
| [ENERGY-CENTER](docs/ENERGY-CENTER.md) | Energy Center |
| [TROUBLESHOOTING](docs/TROUBLESHOOTING.md) | typowe problemy |
| [PROJECT-STATE](docs/PROJECT-STATE.md) | stan techniczny i roadmapa |
| [CHANGELOG](CHANGELOG.md) | historia wersji |

---

## Rozwój i testy

- Kod: `custom_components/sinum_home_assistant/`.
- Testy: `python3 -m pytest -q` (44 testów), `ruff check`.
- CI: lint, tests, hassfest, HACS.
- Lab: realna `sinum_lite` + mocki dla brakującego sprzętu.
- Zasady i kontekst: [DEVELOPMENT](docs/DEVELOPMENT.md), [PROJECT-STATE](docs/PROJECT-STATE.md).

---

## Licencja

Kod jest udostępniany na licencji **Source-Available (non-commercial, modification restricted)** — Copyright © 2026 **Łukasz Kusiński**. Bezpłatne użycie w prywatnych instalacjach Home Assistant; zakaz komercyjnego wykorzystania i publicznego rozpowszechniania zmodyfikowanych wersji bez zgody. Pełna treść: [LICENSE](LICENSE).

**Sinum** i **TECH Sterowniki** są znakami towarowymi TECH Sterowniki Sp. z o.o. Projekt jest niezależny i nieoficjalny.

---

## English

**Sinum Home Assistant** is an independent Home Assistant integration for **Sinum** hubs by **TECH Sterowniki**. It prefers a **local LAN/Wi-Fi connection** (REST + WebSocket, ~1 s updates), uses **Sinum Cloud** as a fallback, and supports an **auto mode** that fails over local → cloud and returns to local when the hub is reachable again.

It provides native climate, covers, relays, cameras, scenes, automations, alarm zones, fan coils, LoRa/Modbus devices, diagnostics and firmware update entities, plus a bidirectional **Home Assistant / Zigbee2MQTT ↔ Sinum** bridge.

**Highlights:** local-first/auto/cloud transports; local and cloud WebSocket push; radiator actuators; Satel alarm zones; SBus/WTP fan coils; LoRa sensors/relays; Modbus energy/PV/battery/charger; bridge lifecycle cleanup; SBUS/SLink/system-module firmware install from HA (WTP updates remain app-only).

**Current release:** `1.30.0` · 44 tests · CI green · lab `sinum_lite` with 150 entities / 52 devices, 0 unavailable, 7 bridge mappings. See [docs/README.md](docs/README.md), [DIAGNOSTICS-AUDIT](docs/DIAGNOSTICS-AUDIT.md) and [CHANGELOG](CHANGELOG.md).

**Limitations:** WTP firmware updates are app-only; the lab camera source is currently unavailable (RTSP 404); hardware for physical alarm/fan/OCPP/SLink/TECH tests is not present; Modbus control covers the charger only.

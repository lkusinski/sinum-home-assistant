# Sinum Home Assistant

<p align="center">
  <img src="assets/banner.png" alt="Sinum Home Assistant Banner" width="800">
</p>

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-18BCEE.svg)](https://www.home-assistant.io)
[![License: Source--Available](https://img.shields.io/badge/License-Source--Available-blue.svg)](LICENSE)
[![Validate](https://github.com/lkusinski/sinum-home-assistant/actions/workflows/validate.yml/badge.svg)](https://github.com/lkusinski/sinum-home-assistant/actions/workflows/validate.yml)

**Sinum Home Assistant** to niezależna, zaawansowana integracja dla central i automatyki domowej **Sinum** firmy **TECH Sterowniki**.

Integracja obsługuje **lokalne API centrali** (domyślnie i zalecane, jeśli centrala jest w tej samej sieci — Ethernet lub Wi-Fi; REST + WebSocket), **chmurę Sinum Cloud API** jako fallback oraz **tryb automatyczny** (local-first z fallbackiem do chmury i powrotem do local). Automatycznie mapuje pokoje 1:1 na obszary Home Assistant i udostępnia natywne encje klimatu, pogody, przekaźników, rolet, kamer, scen, automacji, harmonogramów, diagnostyki (w tym baterii/sygnału WTP) oraz aktualizacji oprogramowania. Zawiera także wbudowany, działający asynchronicznie dwukierunkowy most **Home Assistant / Zigbee2MQTT ↔ Sinum** (`SinumBridge`) z tłumieniem echa, push w czasie rzeczywistym i obsługą świateł, rolet, kontaktronów, bram, czujników i klimatyzacji.

---

## Spis treści

- [Główne możliwości](#główne-możliwości)
- [Szczery stan integracji (Co działa, a czego brakuje)](#szczery-stan-integracji)
- [Architektura integracji i mostu](#architektura-integracji-i-mostu)
- [Instalacja](#instalacja)
- [Konfiguracja](#konfiguracja)
- [Encje i platformy](#encje-i-platformy)
- [Dostępne usługi](#dostępne-usługi)
- [Wbudowany most HA / Z2M ↔ Sinum](#wbudowany-most-ha--z2m--sinum)
- [Dokumentacja szczegółowa](#dokumentacja-szczegółowa)
- [Prawa autorskie i znaki towarowe](#prawa-autorskie-i-znaki-towarowe)
- [English Documentation](#english)

---

## Główne możliwości

- **Transporty: lokalny, chmurowy i auto**: Domyślnie **lokalne połączenie** z centralą (Ethernet lub Wi-Fi) — bezpośredni REST + WebSocket, ~1 s odświeżania i brak zależności od chmury. Chmura Sinum pozostaje fallbackiem; tryb **auto** preferuje local, przełącza się na cloud przy awarii i wraca do local po odzyskaniu sieci. Ten sam model danych i encje.
- **Natywne rolety (`cover`)**: Sterowanie `blind_controller` (WTP/SBUS/SLink): otwórz/zamknij, pozycja 0–100%, stop i tilt.
- **Głowica grzejnikowa (`number`)**: `radiator_actuator` — otwarcie zaworu 0–100% (`opening`) dla WTP i modułów custom; sensory `opening`/`valve_temperature`, atrybuty min/max/emergency/bateria/sygnał.
- **Analog output (`number`)** i **kalibracja głowicy (`button`)**: wartość analogowa custom device (min/max/jednostka) oraz przycisk kalibracji `radiator_actuator` (WTP i moduły custom).
- **Zdarzenia przycisków (`event`)**: fizyczne przyciski WTP/SBUS jako `event` (`pressed` z `action` i licznikiem), wykrywane przez polling/WebSocket.
- **Wirtualne integratory**: `relay_integrator` jako `switch`, `blind_controller_integrator` jako `cover` oraz `dimmer_rgb_integrator` jako `light` (jasność, RGB/temperatura gdy obsługiwane).
- **Wirtualne integratory**: `relay_integrator` jako `switch` (turn_on/off, synchronizacja przekaźników) oraz `blind_controller_integrator` jako `cover` (open/close/position/stop).
- **Wirtualne bramy (`cover`)**: `garage_gate`/`sliding_gate`/`swing_gate` — open/close/stop, stany open/opening/closed/closing/no_move/moving i atrybuty (operating_logic, durations, associations).
- **Furtki (`lock`)**: Wirtualne furtki Sinum (`wicket`) jako encje `lock` z komendami `lock`/`unlock` i stanem `locked`/`unlocked`/`closed`/`open`.
- **Sceny i automacje Sinum**: Sceny jako encje `scene` (`activate`), automacje jako `switch` (`enable`/`disable`) z atrybutami stanu i błędów.
- **Lokalny push WebSocket**: Tryb LAN nasłuchuje `/api/v1/ws`; zmiany urządzeń/scen/automacji odświeżają encje w ~1 s (z reconnectem).
- **Diagnostyka WTP (opcjonalna)**: Bateria i sygnał urządzeń WTP jako encje diagnostyczne (domyślnie wartości w atrybutach).
- **Kamery Sinum (`camera`)**: Urządzenia `video`/`ip_camera` z RTSP są wystawiane jako encje `camera` (snapshot base64 + stream RTSP); działa w labie LAN.
- **Natywne encje klimatu (`climate`)**: Pełna obsługa termostatów pokojowych i regulatorów WTP. Odczyt temperatury bieżącej, nastawa temperatury zadanej z krokiem 0.5 °C, tryby pracy HVAC oraz stan aktywności (`hvac_action`: grzanie / chłodzenie / bezczynność / wyłączone).
- **Automatyczne obszary 1:1 z pokojami Sinum**: Każdy pokój zdefiniowany w centrali Sinum staje się obszarem (Area) w Home Assistant z automatycznie przypisanymi encjami temperatury i wilgotności.
- **Kompletna stacja pogodowa (`weather` + sensory)**: Warunki bieżące oraz prognoza godzinowa i dzienna z centrali Sinum (temperatura, wilgotność, ciśnienie, prędkość wiatru, indeks UV, promieniowanie słoneczne).
- **Bezpieczne sterowanie przekaźnikami**:
  - Wolne wyjścia przekaźnikowe centrali jako przełączniki (`switch`).
  - Przekaźniki przypisane do stref termostatów są bezpiecznie wystawiane jako sensory dwustanowe (`binary_sensor`) i atrybuty diagnostyczne (`relay_ids`, `relay_states`, `relay_last_changes`), chroniąc instalację przed konfliktami ze sterownikiem Sinum.
- **Monitoring aktualizacji firmware (`update`)**: Encje aktualizacji dla centrali, sterowników, transceiverów i modułów rozszerzeń (wykrywa również wersje dostępne w chmurze, niewidoczne jeszcze w aplikacji mobilnej).
- **Harmonogramy termiczne**: Odczyt aktualnej nastawy z aktywnego harmonogramu, stan aktywności oraz temperatura zapasowa w atrybutach.
- **Wbudowany most dwukierunkowy (`SinumBridge`)**: Działa wewnątrz integracji na pętli zdarzeń Home Assistant. Umożliwia wystawienie żarówek (włącz/wyłącz, jasność, RGB, barwa biała Kelvin), rolet/żaluzji (0–100%), kontaktronów, bram (natywny `gate` lub impuls), czujników temp/wilgotności oraz klimatyzacji AC do aplikacji Sinum.
- **Komunikacja push w czasie rzeczywistym**: Most wykorzystuje STOMP/SockJS w chmurze Sinum, a w trybie lokalnym `/api/v1/ws` — zdarzenia Sinum→HA dla relay/light/blind trafiają do Home Assistant w ~1 s.
- **Bezpieczne uwierzytelnianie**: Hasło do konta Sinum jest używane wyłącznie jednorazowo podczas konfiguracji do pobrania tokenów. W konfiguracji zapisywany jest wyłącznie `refresh_token`, a tokeny dostępowe odnawiają się automatycznie w pamięci.

---

## Szczery stan integracji

Poniższa macierz przedstawia rzeczywisty, rzetelny stan wdrożenia — bez koloryzowania. Rozróżniamy to, co zostało zweryfikowane na fizycznym sprzęcie w działającej instalacji domowej, co sprawdzono na laboratoryjnej ławce testowej, a co stanowi ograniczenie lub plan na przyszłość.

| Funkcja / Komponent | Status | Środowisko weryfikacji | Szczegóły i uwagi |
|---|:---:|---|---|
| **Chmura Sinum Cloud API & OAuth2** | ✅ Przetestowane | Fizyczna instalacja domowa | Fallback dla central zdalnych: logowanie, odnawianie `refresh_token`, obsługa błędów sieci i restartów. |
| **Auto failover local ↔ cloud** | ✅ Przetestowane | Dedykowany lab LAN/WiFi | Local-first, cloud przy awarii, powrót do local po odzyskaniu; restart mostu/streamu. Testy: `.241→.244→.241`, restart HA przy local down, 2 min stabilności; po przełączeniu pełny reconcile Sinum→HA. |
| **Lokalne API (`connection_mode: local`)** | ✅ Przetestowane / domyślne | Dedykowany lab LAN/WiFi | REST `/api/v1` + token integracji (auto-token przez login lub istniejący token); na `sinum_lite` **141 encji / 50 urządzeń**, zapis i push WebSocket (~1 s). Wybór Ethernet/Wi-Fi jest po stronie centrali. |
| **Reconfigure połączenia** | ✅ Przetestowane | Dedykowany lab LAN | Zmiana trybu/hosta/tokenu bez usuwania wpisu; encje, urządzenia i mapowania mostu zachowane. |
| **Natywne rolety (`cover`)** | ✅ Przetestowane | Dedykowany lab LAN | `blind_controller` (WTP/SBUS/SLink): open/close/position/stop/tilt. Pozycja przez `target_opening`/`target_tilt`, stop komendą. |
| **Furtki (`lock`)** | ✅ Przetestowane | Dedykowany lab LAN | Wirtualna furtka (`wicket`) jako `lock`: lock/unlock, stan locked/unlocked/closed/open, atrybuty `unlock_duration`/associations; czyszczenie po usunięciu. |
| **Głowica grzejnikowa (`number`)** | ✅ Moduł custom / ⏳ fizyczna | Dedykowany lab LAN | `radiator_actuator`: `number` otwarcia 0–100%, sensory `opening`/`valve_temperature`; na module custom 40%→40, 70%→70. Fizyczna głowica w skrzynce **nie jest jeszcze sparowana**. |
| **Wirtualna brama (`cover`)** | ✅ Przetestowane | Dedykowany lab LAN | `garage_gate`/`sliding_gate`/`swing_gate`: open/close/stop, mapowanie stanów, operating_logic/durations/associations; test na wirtualnej bramie z relay+wejściem. |
| **Integrator przekaźników (`switch`)** | ✅ Przetestowane | Dedykowany lab LAN | `relay_integrator`: turn_on/off, synchronizacja relay 17/18; atrybuty blind_duration/associations. |
| **Integrator rolet (`cover`)** | ✅ Przetestowane | Dedykowany lab LAN | `blind_controller_integrator`: open/close/position/stop, `last_set_target_opening`, action_in_progress/lift description. |
| **Integrator dimmer/RGB (`light`)** | ✅ Przetestowane | Dedykowany lab LAN | `dimmer_rgb_integrator`: on/off, jasność 0–100% (80→40→70); moduł stowarzyszony podąża; RGB/temp gdy obsługiwane. |
| **Analog output (`number`)** | ✅ Przetestowane | Dedykowany lab LAN | Custom `analog_output`: wartość 42/80, min/max/jednostka (mV) z modułu. |
| **Kalibracja głowicy (`button`)** | ✅ Przetestowane | Dedykowany lab LAN | `radiator_actuator`: przycisk kalibracji (WTP/custom); komenda przyjęta. |
| **Zdarzenia przycisków (`event`)** | ✅ Entity / ⏳ fizyczny test | Dedykowany lab LAN | Przyciski WTP jako `event` (`pressed`, action/buttons_count); encje utworzone; test fizycznego naciśnięcia do wykonania. |
| **Sceny i automacje Sinum** | ✅ Przetestowane | Dedykowany lab LAN | Sceny jako encje `scene` (`activate`), automacje jako `switch` (`enable`/`disable`), z atrybutami enabled/banned/błędy. |
| **Lokalny push WebSocket** | ✅ Przetestowane | Dedykowany lab LAN | `ws://<host>/api/v1/ws`; zdarzenia device/scene/automation odświeżają encje w ~1 s, z reconnectem. |
| **Lifecycle mapowań mostu** | ✅ Przetestowane | Dedykowany lab LAN | Od 1.22.0 most prune mapowania po zdjęciu etykiety z encji/urządzenia i usuwa urządzenia `integration_uid: z2m-bridge`; test `switch.ac` 7→6→7 (stare `HA · AC` id 10 usunięte, nowe id 28). |
| **Obszary (Areas) 1:1 z pokojami Sinum** | ✅ Przetestowane | Fizyczna instalacja domowa | 9 pokoi zmapowanych automatycznie, przypięte sensory temp/wilgotności. |
| **Termostaty pokojowe i WTP (`climate`)** | ✅ Przetestowane | Fizyczna instalacja domowa | Odczyt temp, nastawa zadana (krok 0.5 °C), `hvac_action` (heating/idle/off). |
| **Stacja pogodowa & prognoza (`weather`)** | ✅ Przetestowane | Fizyczna instalacja domowa | Warunki bieżące, prognoza godzinowa i dzienna, indeks UV, ciśnienie, wiatr. |
| **Wolne przekaźniki centrali (`switch`)** | ✅ Przetestowane | Fizyczna instalacja domowa | Sterowanie ON/OFF wolnymi wyjściami przekaźnikowymi centrali. |
| **Przekaźniki termostatów (strefowe)** | ✅ Przetestowane | Fizyczna instalacja domowa | Wyłącznie odczyt jako `binary_sensor` + atrybuty. Chmura Sinum odrzuca bezpośrednie przełączanie. |
| **Aktualizacje firmware (`update`)** | ✅ Odczyt / ✅ SBUS install | Lab + mock | Odczyt wersji; SBUS/SLink/system modules mogą rozpocząć update z HA. WTP: tylko aplikacja Sinum (brak endpointu lokalnego). Audyt: `docs/DIAGNOSTICS-AUDIT.md`. |
| **Harmonogramy termiczne** | ✅ Przetestowane | Fizyczna instalacja domowa | Encje sensora temperatury harmonogramu i binary_sensor aktywności. |
| **Most: Żarówki Z2M/HA (`color_picker`)** | ✅ Przetestowane | Fizyczna instalacja domowa | Dwukierunkowe sterowanie: on/off, jasność, kolor RGB, temperatura barwowa (Kelvin). |
| **Most: Kontaktrony drzwi/okien** | ✅ Przetestowane | Fizyczna instalacja domowa | Zmiana stanu w HA aktualizuje widget tekstowy w Sinum (`Otwarte`/`Zamknięte`). |
| **Most: Brama garażowa (impulsowa)** | ✅ Przetestowane | Fizyczna instalacja domowa | Sterowanie impulsem, obsługa odwróconego czujnika zamknięcia (`invert: true`). |
| **Most: Sensory temperatury i wilgotności** | ✅ Przetestowane | Fizyczna instalacja domowa | Wartość numeryczna w chmurze + formatowany element tekstowy w UI Sinum. |
| **Most: Push WebSocket STOMP/SockJS** | ✅ Przetestowane | Fizyczna instalacja domowa | Zdarzenia z Sinum trafiają do HA w ~0.45–0.9 s; eliminacja pętli zwrotnych (echo). |
| **Most: lokalny WebSocket Sinum→HA** | ✅ Przetestowane | Dedykowany lab LAN | `/api/v1/ws`: relay/light/blind i custom modules aktualizują HA; `last_sinum_event` w health; echo/`_ha_last` chroni przed pętlą. |
| **Wirtualne urządzenia natywne Sinum** | 🧪 LAB Bench | Wirtualna centrala / LAB | Wirtualny termostat, brama, furtka, heat pump manager, integratory rolet i dimmerów. |
| **Moduł klimatyzacji AC (`ac_module`)** | 🧪 LAB Bench | Moduł Lua w LAB Wirtualne | Dwukierunkowe mapowanie z encją `climate` w HA (tryby auto/cool/heat/fan/dry, nastawa). |
| **32 moduły rozszerzeń Lua Sinum** | 🧪 LAB Bench | Moduły Lua w LAB Wirtualne | Moduły przekaźników, ściemniaczy, RGB, liczników energii/wody, czujników CO2/IAQ/jakości powietrza. |
| **Moduły Lua jako encje HA** | ✅ LAB Bench | LAB Wirtualne | Przekaźnik → `switch`, dimmer/RGB → `light`, klimatyzator → `climate`, pompa ciepła → sensory read-only, sensory i liczniki → `sensor`, wejścia/kontaktrony → `binary_sensor`; moduły należące do mostu są filtrowane. |
| **Energy Center → HA** | ✅ LAB Bench | Chmura Sinum | PV/sieć/budynek/bateria, SOC, zużycie/produkcja dziś i total, eksport, magazyn, waluta. |
| **Bridge health** | ✅ LAB Bench | Wdrożenie docelowe | Diagnostyczny sensor `ok`/`degraded`/`disabled` z licznikami, offline, eventami i błędem. |
| **Klimatyzator (moduł AC → HA)** | ✅ LAB Bench | Moduł AC 1 (LAB) | Tryby off/auto/cool/heat/fan/dry, nastawa, prędkość wentylatora; testowo sterowany z HA. |
| **Alarm Satel (`alarm_control_panel`)** | 🧪 Mock LAB | Wirtualne `alarm_zone` | Stany armed/disarmed/triggered, arm/disarm z PIN; test end-to-end na mocku (brak fizycznej Satel). |
| **Fan coil (`fan`)** | 🧪 Mock LAB | Wirtualny `fan_coil` SBus | Stan/bieg, turn_on/off, boost; test end-to-end na mocku (brak fizycznego fan coila). |
| **LoRa (`sensor`/`binary_sensor`/`switch`)** | 🧪 Mock LAB | Wirtualne urządzenia LoRa | Temperatura, wilgotność, kontaktron, zalanie, dym, wejście i przekaźnik; test na mocku 7 urządzeń. |
| **Modbus — odczyt** | 🧪 Mock LAB | Wirtualne urządzenia Modbus | Temperatura, liczniki energii, falownik, bateria, ładowarka (energia/limit prądu); test na mocku. |
| **Modbus — ładowarka** | 🧪 Mock LAB | Wirtualna ładowarka | Limit prądu, czas ładowania/opóźnienia, start/stop; test usług na mocku. |
| **Most pompy ciepła (heat_pump)** | ✅ LAB Bench | Moduł heat_pump + zdalny climate | `enabled` i temperatura zadana w obie strony; test na module LAB. |
| **Status prac serwisowych Sinum** | ✅ LAB Bench | Chmura Sinum | `binary_sensor` `Prace serwisowe` z `serviceStatus`, `from`, `to`, `message`. |
| **Wszystkie 11 kontrolek UI Sinum** | 🧪 LAB Bench | Wirtualna centrala / LAB | `text`, `switcher`, `progress_bar`, `slider`, `button`, `combo_box`, `device_selector`, `schedule_selector`, `time_picker`, `date_picker`, `color_picker`. |
| **Statystyki InfluxDB dla custom devices** | 🧪 LAB Bench | Wirtualna centrala / LAB | Wstrzykiwanie kodu Lua `statistics:addPoint` generuje punkty pomiarowe dla wykresów w Sinum. |
| **Komunikacja lokalna (LAN)** | ℹ️ Nie testowano | Poza zakresem wdrożenia | Home Assistant i centrala Sinum pracują w niezależnych podsieciach/lokalizacjach. Integracja została zaprojektowana i zweryfikowana pod kątem bezpośredniej komunikacji z oficjalną chmurą Sinum Cloud API, co umożliwia stabilną pracę także w konfiguracjach zdalnych (poza wspólnym LAN). |
| **Kamery RTSP / NVR w Sinum** | ✅ LAN / ⚠️ chmura | Dedykowany lab LAN | W trybie lokalnym `POST parent-devices/video` przyjmuje `video_type=rtsp` z `url` jako **ścieżką** (np. `/kamera_230_sub`); integracja 1.14.0 wystawia encję `camera` (snapshot base64 + RTSP stream). Główny HEVC 2560×1920 → snapshot 500, substream HEVC 640×360 działa. ONVIF w labie: 0 urządzeń. W chmurze nadal ograniczenia. |
| **Rolety i żaluzje (Cover) z HA w Sinum** | ✅ LAB Bench | Moduł Lua `blind_controller` | Encja `cover` → moduł `blind_controller` (0–100%), z lustrem `target_opening` → `current_opening` w Lua. Most tworzy urządzenie niestandardowe automatycznie dla encji/urządzeń z etykietą (`sinumbridge`/`sinum`) albo korzysta z mapowania ręcznego. |
| **Brama garażowa natywna (gate)** | ✅ LAB Bench | Wirtualna brama + kontaktron | Mapowanie ręczne encji `cover` na natywny `gate` (`garage_gate`/`sliding_gate`): `full_open`/`close`/`stop`, stan z kontaktronu, dwukierunkowa synchronizacja z HA. |
| **Status online dla custom sensorów** | ⚠️ Ograniczenie UI | Kosmetyczne zachowanie Sinum | Wirtualne sensory w Sinum zgłaszają stan `unknown` na liście urządzeń, mimo że ich widgety i wartości działają. |
| **Bramy jako przycisk monostabilny** | ✅ Przetestowane | Fizyczna instalacja domowa | Wariant `momentary`: natywny `button` w Sinum wywołuje `script.*`/`input_button.*`/`cover.*`, tekst pokazuje kontaktron, watchdog 3 s. |

---

## Architektura integracji i mostu

Integracja łączy dwie warstwy komunikacji:

```mermaid
flowchart TD
    subgraph Home_Assistant ["Home Assistant Core (Python Async)"]
        Coordinator["Sinum Coordinator\n(Polling 30 s)"]
        HA_Entities["Encje HA\n(climate, weather, sensor, binary_sensor, switch, update)"]
        HA_Bus["HA Event Bus\n(state_changed)"]
        Bridge["SinumBridge\n(async lifecycle)"]
    end

    subgraph Sinum_Cloud ["Chmura Sinum (backend.prd.sinum24.com)"]
        OAuth["OAuth2 Server\n(/oauth/token)"]
        REST_API["REST Proxy API\n(/proxy/devices, /rooms, /weather)"]
        STOMP_WS["WebSocket SockJS/STOMP\n(/topic/{deviceId})"]
    end

    subgraph Hardware ["Fizyczna Instalacja"]
        Hub["Centrala Sinum\n(Instalacja domowa)"]
        Thermostats["Termostaty WTP\n& Siłowniki grzewcze"]
        Z2M_Devices["Urządzenia Zigbee2MQTT\n(Światła, Bramy, Kontaktrony)"]
    end

    Coordinator -->|GET /rooms, /devices, /weather| REST_API
    Coordinator --> HA_Entities
    HA_Entities -->|PATCH zadana temperatura, switch| REST_API
    OAuth -.->|Access & Refresh Token| Coordinator

    HA_Bus -->|Etykieta sinumbridge| Bridge
    Bridge -->|PATCH wirtualne urządzenia / elementy| REST_API
    STOMP_WS -->|Zdarzenia w czasie rzeczywistym| Bridge
    Bridge -->|Wywołanie usług HA| HA_Bus

    REST_API <--> Hub
    Hub <--> Thermostats
    Z2M_Devices <--> HA_Bus
```

1. **Sinum → Home Assistant**:
   - Coordinator odświeża dane w konfigurowalnym interwale (domyślnie 30 s); w trybie lokalnym zdarzenia WebSocket przyspieszają aktualizacje do ~1 s.
   - Generuje i aktualizuje stan encji klimatu, pogody, przekaźników i sensorów.
   - Odpowiedzi są filtrowane pod kątem urządzeń oznaczonych `integration_uid: z2m-bridge`, dzięki czemu wirtualne urządzenia mostu nie tworzą zapętlonych duplikatów w Home Assistant.
2. **Home Assistant ↔ Sinum (Most `SinumBridge`)**:
   - Wybiera encje oznaczone etykietą w Home Assistant (domyślnie **`sinumbridge`**, z zachowaniem wstecznej kompatybilności dla etykiety `sinum`).
   - Reaguje na zdarzenia `state_changed` na magistrali Home Assistant i natychmiast wysyła polecenia REST/PATCH do wirtualnych odpowiedników w chmurze Sinum.
   - Utrzymuje asynchroniczne połączenie WebSocket STOMP/SockJS z chmurą Sinum lub lokalny `/api/v1/ws`. Zmiany wykonane przez użytkownika w aplikacji Sinum natychmiast wywołują odpowiednie usługi w Home Assistant (w trybie lokalnym relay/light/blind/custom modules).
   - Posiada mechanizm tłumienia echa (`echo suppression`), zapobiegający pętlom sprzężenia zwrotnego pomiędzy systemami.

---

## Instalacja

### HACS (Rekomendowane)

1. Upewnij się, że masz zainstalowany **HACS** w Home Assistant.
2. Przejdź do **HACS → Integracje**.
3. Kliknij menu w prawym górnym rogu (trzy kropki) i wybierz **Niestandardowe repozytoria**.
4. Wklej adres repozytorium:
   ```text
   https://github.com/lkusinski/sinum-home-assistant
   ```
5. Wybierz kategorię **Integracja** i kliknij **Dodaj**.
6. Wyszukaj **Sinum Home Assistant**, kliknij **Pobierz** i zrestartuj Home Assistant.
7. Po restarcie przejdź do **Ustawienia → Urządzenia i usługi → Dodaj integrację** i wybierz **Sinum Home Assistant**.

[![Otwórz w HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=lkusinski&repository=sinum-home-assistant&category=integration)

### Instalacja ręczna

1. Pobierz najnowsze wydanie z zakładki [Releases](https://github.com/lkusinski/sinum-home-assistant/releases).
2. Skopiuj katalog `custom_components/sinum_home_assistant` do folderu `config/custom_components/` w Twojej instalacji Home Assistant.
3. Zrestartuj Home Assistant.
4. Przejdź do **Ustawienia → Urządzenia i usługi → Dodaj integrację** i wyszukaj **Sinum Home Assistant**.

---

## Konfiguracja

W kreatorze konfiguracji (UI) najpierw wybierz **tryb połączenia**:

1. **Lokalnie — zaloguj się (zalecane)** — podaj:
   - **adres centrali** (IP lub host, Ethernet albo Wi-Fi — z punktu widzenia HA to ten sam transport lokalny),
   - **lokalny użytkownik i hasło centrali**.
   HA loguje się jednorazowo, tworzy token integracji „Home Assistant” i zapisuje **tylko token**.
2. **Lokalnie — istniejący token** — podaj adres centrali i statyczny token z UI:
   *Ustawienia → System → Integracje → Dodaj token integracji*.
3. **Automatycznie (local → cloud → local)** — podaj dane lokalne i chmurowe; HA preferuje local, a przy awarii przełącza się na cloud i wraca do local po odzyskaniu centrali.
4. **Chmura Sinum (fallback)** — dla central zdalnych lub gdy lokalne API jest niedostępne:
   - **e-mail** i **hasło** do konta Sinum,
   - **cloud device ID (`uid`)** z aplikacji/ustawień centrali.

> [!NOTE]
> Nowe instalacje domyślnie proponują połączenie lokalne. Wybór Ethernet/Wi-Fi należy do centrali — integracja używa jej adresu lokalnego w obu przypadkach. W trybie chmurowym hasło jest używane jednorazowo w OAuth2 i zapisywany jest tylko `refresh_token`; w trybie lokalnym zapisywany jest token integracji, który można w każdej chwili unieważnić w UI centrali.

### Dlaczego lokalnie?

| Kryterium | Lokalnie (Ethernet/Wi-Fi) | Chmura |
|---|---|---|
| Opóźnienie aktualizacji | **~1 s** dzięki WebSocket (`/api/v1/ws`) | do ~30 s (polling) |
| Zależność od internetu | **brak** | wymaga chmury Sinum |
| Konfiguracja | adres + login lokalny (auto-token) lub istniejący token | e-mail/hasło + cloud device ID |
| Zdalny dostęp | wymaga VPN/Tailscale do sieci centrali | **działa z każdego miejsca** |
| Bezpieczeństwo | token integracji można unieważnić w UI | refresh token OAuth2 |

Wybór **Ethernet czy Wi-Fi** nie jest osobnym trybem integracji: HA łączy się z lokalnym adresem centrali, a centrala decyduje, którym interfejsem wychodzi do sieci. Gdy centrala jest w tej samej sieci co HA, tryb lokalny jest preferowany. Chmura pozostaje świadomym fallbackiem — nie jest automatycznie przełączana, bo wymaga innych danych logowania.

### Dostępne opcje integracji

W dowolnym momencie możesz zmienić ustawienia integracji w **Ustawienia → Urządzenia i usługi → Sinum Home Assistant → Konfiguruj**:

| Opcja | Domyślnie | Zakres | Opis |
|---|:---:|:---:|---|
| **Interwał odświeżania** | `30 s` | 15–300 s | Cykl pełnego odczytu; w trybie lokalnym WebSocket przyspiesza aktualizacje do ~1 s. |
| **Włącz stację pogodową** | `Włączona` | Tak / Nie | Tworzy encję pogody oraz czujniki wiatru, ciśnienia, UV i nasłonecznienia. |
| **Włącz moduły systemowe** | `Włączona` | Tak / Nie | Dodaje diagnostykę extenderów, transceiverów i modułów radiowych. |
| **Włącz harmonogramy** | `Włączona` | Tak / Nie | Dodaje encje harmonogramów ogrzewania i ich bieżącego stanu. |
| **Włącz most do Sinum** | `Włączony` | Tak / Nie | Uruchamia asynchroniczny most `SinumBridge` dla wybranych urządzeń HA. |
| **Etykieta urządzeń mostu** | `sinumbridge` | Tekst | Urządzenia i encje HA oznaczone tą etykietą będą synchronizowane z Sinum. |
| **Domyślny pokój Sinum dla mostu** | `0` | Liczba ID | ID pokoju Sinum, do którego trafiają nowo tworzone wirtualne urządzenia (`0` = bez przypisania). |

---

## Encje i platformy

Integracja udostępnia następujące platformy:

- **`alarm_control_panel`**: Strefy alarmowe Satel — stan armed/disarmed/triggered, uzbrajanie (PIN) i rozbrajanie.
- **`fan`**: Fan coile SBus/WTP — stan i bieg; SBus obsługuje turn_on/turn_off/boost, WTP jest read-only.
- **`climate`**: Termostaty pokojowe Sinum oraz regulatory WTP.
  - Sterowanie temperaturą zadaną (krok 0.5 °C).
  - Odczyt temperatury bieżącej.
  - Informacja o trybie pracy (`hvac_action`: heating / cooling / idle / off).
  - W atrybutach: przypisane przekaźniki grzewcze, ich stany oraz wiek ostatniej zmiany.
- **`weather`**: Pełna prognoza pogody dla lokalizacji centrali.
  - Stan bieżący, prognoza godzinowa i prognoza dzienna.
- **`sensor`**: Temperatura, wilgotność, poziom baterii, jakość sygnału radiowego, czasy pracy centrali, adres IP, opóźnienie sieciowe, harmonogramy; sensory LoRa oraz odczytowe Modbus (energia, PV, bateria, ładowarka).
- **`binary_sensor`**: Stan otwarcia okien (kontaktrony), stan aktywności grzania/chłodzenia, osiągnięcie temperatury docelowej, ostrzeżenia systemowe oraz bezpieczny stan przekaźników strefowych.
- **`switch`**: Niezależne, wolne wyjścia przekaźnikowe centrali Sinum oraz moduły relay.
- **`cover`**: Rolety `blind_controller` (WTP/SBUS/SLink) — pozycja, stop, tilt — oraz wirtualne bramy (`gate`).
- **`light`**: Moduły custom dimmer/RGB oraz wirtualne integratory dimmer/RGB (jasność, kolor, temperatura barwowa).
- **`scene`**: Sceny Sinum (`activate`).
- **`camera`**: Kamery `video`/`ip_camera` (snapshot base64 + RTSP stream).
- **`lock`**: Wirtualne furtki (`wicket`) — lock/unlock.
- **`number`**: Głowica grzejnikowa (`radiator_actuator`) — otwarcie zaworu 0–100%; analog output (custom module) — wartość w jednostce modułu.
- **`button`**: Kalibracja głowicy grzejnikowej (`radiator_actuator`).
- **`event`**: Zdarzenia fizycznych przycisków WTP/SBUS.
- **`update`**: Dostępność aktualizacji oprogramowania dla centrali i urządzeń podrzędnych.

---

## Dostępne usługi

Integracja rejestruje następujące usługi w Home Assistant:

### 1. `sinum_home_assistant.set_virtual_temperature`
Wysyła wartość temperatury z Home Assistant do wirtualnego czujnika temperatury w Sinum. Umożliwia przekazanie pomiaru z dowolnego sensora Zigbee, BLE, ESPHome lub encji pomocniczej do sterownika Sinum.

```yaml
action: sinum_home_assistant.set_virtual_temperature
data:
  device_id: 124
  temperature: 21.8
```

### 2. `sinum_home_assistant.refresh`
Wymusza natychmiastowe odpytanie chmury Sinum przez koordynatora, bez oczekiwania na upływ 30-sekundowego interwału.

```yaml
action: sinum_home_assistant.refresh
```

---

## Wbudowany most HA / Z2M ↔ Sinum

Most `SinumBridge` rozwiązuje częsty problem: jak w jednej aplikacji Sinum kontrolować zarówno ogrzewanie TECH, jak i żarówki, kontaktrony czy bramy podłączone do Home Assistant / Zigbee2MQTT.

### Jak dodać urządzenie do mostu?
1. Otwórz Home Assistant i przejdź do rejestru urządzeń lub encji (**Ustawienia → Urządzenia i usługi → Urządzenia/Encje**).
2. Dodaj etykietę **`sinumbridge`** do urządzenia lub encji, którą chcesz widzieć w Sinum.
3. Most automatycznie utworzy odpowiednie wirtualne urządzenie w chmurze Sinum i rozpocznie dwukierunkową synchronizację stanu.

### Obsługiwane typy urządzeń w moście:

| Typ w HA | Wariant Sinum | Elementy UI Sinum | Obsługiwane funkcje |
|---|---|---|---|
| **Światło (`light`)** | `generic` | `color_picker` | Włącz/Wyłącz, Jasność (0–100%), Kolor RGB, Barwa biała (Kelvin). |
| **Kontaktron (`binary_sensor`)** | `two_state_input_sensor` | `text` | Stan otwarcia (`Otwarte` / `Zamknięte`), obsługa inwersji. |
| **Brama garażowa / wjazdowa** | `momentary` (custom) | `button` + `text` | Przycisk `pulse_button` wywołuje akcję HA; `contact_state` pokazuje kontaktron; watchdog 3 s. |
| **Temperatura (`sensor`)** | `temperature_sensor` | `text` (tekst-default) | Wartość numeryczna + czytelny format np. `21.4 °C`. |
| **Wilgotność (`sensor`)** | `humidity_sensor` | `text` (tekst-default) | Wartość numeryczna + czytelny format np. `55.0 %`. |
| **Wielkości analogowe (moc, energia, bateria)** | `analog_input` / `energy_meter` | Wartości wariantu | Jednostki dopasowane automatycznie (W, kWh, %, V). |
| **Klimatyzator (`climate`)** | `custom_device_module` | Moduł AC | Tryby pracy (auto, chłodzenie, grzanie, wentylator, osuszanie), nastawa temperatury. |

---

## Dokumentacja szczegółowa

Więcej informacji technicznych i poradników znajduje się w katalogu `docs/`:

- [Instalacja krok po kroku](docs/INSTALL.md)
- [Szczegółowa konfiguracja opcji](docs/CONFIGURATION.md)
- [Katalog encji i atrybutów](docs/ENTITIES.md)
- [Architektura mostu Z2M ↔ Sinum](docs/BRIDGE-Z2M.md)
- [Moduły rozszerzeń Lua w Sinum](docs/SINUM-LUA-MODULES.md)
- [Energy Center Sinum — API i plan integracji](docs/ENERGY-CENTER.md)
- [Rozwiązywanie problemów (Troubleshooting)](docs/TROUBLESHOOTING.md)
- [Polityka prywatności i bezpieczeństwa danych](docs/PRIVACY.md)
- [Klasyfikacja encji i zalecane etykiety](docs/LABELS.md)
- [Stan techniczny projektu i roadmapa](docs/PROJECT-STATE.md)
- [Lokalne API Sinum — analiza i roadmapa](docs/API-LOCAL.md)
- [Źródła i projekty pokrewne](docs/SOURCES.md)
- [Test i ograniczenia kamer](docs/CAMERA.md)
- [Przegląd runtime B7 — 2026-12-03](docs/RUNTIME-REVIEW-2026-12-03.md)

---

## Prawa autorskie i znaki towarowe

- Kod integracji jest udostępniany na licencji **Source-Available (do użytku niekomercyjnego)** — Copyright © 2026 **Łukasz Kusiński**. Wszelkie prawa zastrzeżone. Dozwolone jest bezpłatne używanie w prywatnych instalacjach Home Assistant; zabrania się komercyjnego wykorzystania oraz publikacji zmodyfikowanych wersji (forków) bez uprzedniej pisemnej zgody autora. Zobacz pełną treść: [LICENSE](LICENSE).
- Nazwy **Sinum** oraz **TECH Sterowniki** są zarejestrowanymi znakami towarowymi firmy **TECH Sterowniki Sp. z o.o.**
- Ten projekt jest niezależną, społecznościową integracją Home Assistant i nie jest oficjalnym produktem firmy TECH Sterowniki Sp. z o.o.

---

## English

**Sinum Home Assistant** is a native, comprehensive Home Assistant integration for **Sinum** heating and home automation systems manufactured by **TECH Sterowniki**.

It supports the **local hub API** (default and recommended when Home Assistant and the hub share a network, over Ethernet or Wi-Fi; REST + WebSocket), the **Sinum Cloud API** as fallback, and an **automatic mode** (local-first, cloud failover, automatic return to local). It maps rooms 1:1 to Home Assistant Areas and provides native entities for climate, weather, relays, covers, cameras, scenes, automations, schedules, diagnostics (including WTP battery/signal) and firmware updates. It also includes an asynchronous, real-time bidirectional **Home Assistant / Zigbee2MQTT ↔ Sinum bridge** (`SinumBridge`) with echo suppression and support for lights, covers, contacts, gates, sensors and AC.

### Key Features

- **Local, cloud and automatic transports**: Local connection is the default and is recommended when the hub is on the same network (Ethernet or Wi-Fi); it provides direct REST + WebSocket and ~1 s updates without cloud dependency. Cloud remains a fallback; automatic mode switches local→cloud on failure and returns to local when the hub recovers.
- **Native Covers**: `blind_controller` devices (WTP/SBUS/SLink) with open/close, position 0–100%, stop and tilt.
- **Analog output and radiator calibration**: a `number` for custom analog outputs and a calibration `button` for radiator actuators.
- **Button events (`event`)**: physical WTP/SBUS buttons exposed as `pressed` events with action/counter attributes.
- **Virtual integrators**: `relay_integrator` as a switch, `blind_controller_integrator` as a cover, and `dimmer_rgb_integrator` as a light (brightness, RGB/temperature when supported).
- **Virtual gates (`cover`)**: `garage_gate`/`sliding_gate`/`swing_gate` with open/close/stop, state mapping and attributes (operating logic, durations, associations).
- **Wickets (lock)**: Sinum virtual wickets as `lock` entities with lock/unlock and locked/unlocked/closed/open state.
- **Radiator actuator (`number`)**: `radiator_actuator` valve opening 0–100% for WTP and custom modules, with opening/valve-temperature sensors and min/max/battery/signal attributes.
- **Scenes and Automations**: Sinum scenes as `scene` entities and automations as `switch` entities with enabled/banned/error attributes.
- **Local WebSocket Push**: The local mode listens on `/api/v1/ws`; device/scene/automation events refresh entities in ~1 s with reconnect.
- **WTP Diagnostics (opt-in)**: Battery and signal sensors for WTP devices (values remain available as attributes by default).
- **Native Climate Entities**: Room thermostats and WTP temperature regulators with 0.5 °C setpoint control, current temperature tracking, HVAC modes, and heating/cooling action states (`hvac_action`).
- **Automatic 1:1 Area Mapping**: Sinum rooms are mirrored as Home Assistant Areas with temperature and humidity entities assigned automatically.
- **Weather Station & Forecasts**: Hourly and daily weather forecasts, solar irradiance, UV index, wind speed, atmospheric pressure, and humidity.
- **Safe Relay Management**: Free relay outputs are exposed as switches; thermostat-controlled heating relays are exposed as read-only binary sensors and diagnostic attributes to prevent equipment damage and conflicting logic.
- **Firmware Update Tracking**: Monitors available firmware updates for the hub, parent controllers, repeaters, and transceivers directly from the cloud.
- **Built-in Async Bridge (`SinumBridge`)**: Bridges Zigbee2MQTT lights (RGB, color temperature in Kelvin, brightness), covers/blinds, door/window contacts, native garage gates, momentary gate/fence buttons, environmental sensors, and AC modules into Sinum using standard Home Assistant device/entity labels (default: `sinumbridge`).
- **Real-Time Push via WebSocket**: The bridge listens to Sinum cloud STOMP/SockJS events and, in local mode, to `/api/v1/ws`; local relay/light/blind/custom-module changes reach Home Assistant in ~1 s with built-in echo suppression.
- **Serialized Cloud Requests**: All calls share one per-entry request lock (the cloud allows one request in flight per hub), with retry/backoff for `429`/`5xx` and automatic token refresh.
- **Momentary Gate Buttons**: Garage gates and fences use a native Sinum `button` plus a contact-state text element, call HA scripts/buttons/covers, and enforce a 3 s watchdog.
- **Availability Propagation**: `unavailable`/`unknown` Home Assistant entities mark their Sinum virtual device as `offline`; actions are ignored until the entity recovers.
- **Secure OAuth2 Authentication**: Passwords are used only once during initial setup; only the `refresh_token` is stored, and access tokens rotate in memory automatically.

### Honest Implementation Status

| Feature / Platform | Status | Verified In | Details |
|---|:---:|---|---|
| **Sinum Cloud API & OAuth2** | ✅ Verified | Physical home setup | Automatic token refresh, network reconnects, and session recovery. |
| **Room 1:1 Area Mapping** | ✅ Verified | Physical home setup | 9 rooms mapped with assigned temperature/humidity sensors. |
| **Thermostats & WTP Regulators** | ✅ Verified | Physical home setup | Setpoint adjustments (0.5 °C steps), current temperature, `hvac_action`. |
| **Weather & Daily Forecast** | ✅ Verified | Physical home setup | Current conditions, hourly/daily forecasts, UV index, pressure, wind. |
| **Free Relay Switches** | ✅ Verified | Physical home setup | Reliable ON/OFF switching of unassigned physical relay outputs. |
| **Thermostat-Assigned Relays** | ✅ Verified | Physical home setup | Read-only state sensors & attributes; cloud API rejects direct overrides. |
| **Firmware Update Sensors** | ✅ Verified | Physical home setup | Cloud version detection. Installation triggered via Sinum mobile app. |
| **Bridge: Zigbee Lights (`color_picker`)** | ✅ Verified | Physical home setup | Bidirectional: on/off, brightness, RGB colors, Kelvin white temperatures. |
| **Bridge: Door/Window Contacts** | ✅ Verified | Physical home setup | Real-time state updates in Sinum text elements (`Open` / `Closed`). |
| **Bridge: Impulse Garage Gate** | ✅ Verified | Physical home setup | Pulse command triggers with inverted close-status contact support. |
| **Bridge: Temp / Humidity Sensors** | ✅ Verified | Physical home setup | Numeric values and human-readable text representations in Sinum UI. |
| **Bridge: Real-Time WebSocket Push** | ✅ Verified | Physical home setup | Sub-second latency (~0.45–0.9 s) with bidirectional echo suppression. |
| **Native Virtual Devices** | 🧪 LAB Bench | Virtual testbed | Virtual thermostats, gates, wickets, heat pump managers, blind integrators. |
| **AC Climate Module (`ac_module`)** | 🧪 LAB Bench | Virtual testbed | Bidirectional mapping to HA `climate` (auto/cool/heat/fan/dry modes). |
| **32 Sinum Lua Modules** | 🧪 LAB Bench | Virtual testbed | Validated modules for dimmers, meters, pumps, inverters, and EV chargers. |
| **Lua Modules as HA Entities** | ✅ LAB Bench | Virtual testbed | Relay → `switch`, dimmer/RGB → `light`, sensors/meters → `sensor`, inputs → `binary_sensor`; bridge-owned modules are filtered. |
| **11 Sinum UI Element Types** | 🧪 LAB Bench | Virtual testbed | All custom UI controls rendered and tested against cloud REST endpoints. |
| **InfluxDB Statistics Injection** | 🧪 LAB Bench | Virtual testbed | Lua `statistics:addPoint` scripts generate historical graphs in Sinum. |
| **Local LAN Connection** | ✅ Verified | Dedicated LAN testbed | `connection_mode: local` with a hub address and a static integration token. On a real `sinum_lite` hub it created 141 entities / 50 devices; relay, cover, climate, scene and automation writes were confirmed. Local WebSocket push refreshes state in ~1 s. Details in `docs/API-LOCAL.md`. |
| **RTSP / NVR Video in Sinum** | ✅ LAN / ⚠️ cloud | Dedicated LAN testbed | Local API accepts `POST parent-devices/video` with `video_type=rtsp` and `url` as a **path** (e.g. `/kamera_230_sub`); integration 1.14.0 exposes a `camera` entity (base64 snapshot + RTSP stream). Main HEVC 2560×1920 snapshot failed on the hub, sub-stream HEVC 640×360 works. ONVIF: 0 devices in the lab. Cloud path remains limited. |
| **Covers / Blinds from HA to Sinum** | ✅ LAB Bench | `blind_controller` Lua module | HA `cover` → Sinum `blind_controller` module (0–100%) with a Lua `target_opening` → `current_opening` mirror. The bridge auto-creates a custom device for labeled entities/devices or uses an explicit mapping. |
| **Native Garage Gate** | ✅ LAB Bench | Virtual gate + contact sensor | Manual mapping of an HA `cover` to a native Sinum `gate` (`garage_gate`/`sliding_gate`): `full_open`/`close`/`stop`, contact-driven state and bidirectional sync. |
| **Online Status on Custom Sensors** | ⚠️ Cosmetic | Sinum UI behavior | Virtual custom sensors report `unknown` status in Sinum UI, though values work. |
| **Gates as Monostable Buttons** | ✅ Verified | Physical home setup | `momentary` variant: native Sinum `button` calls `script.*`/`input_button.*`/`cover.*`; `contact_state` text shows the sensor; 3 s watchdog. |

### Installation

1. Add `https://github.com/lkusinski/sinum-home-assistant` as a custom repository in **HACS → Integrations**.
2. Download **Sinum Home Assistant** and restart Home Assistant.
3. Navigate to **Settings → Devices & Services → Add Integration** and select **Sinum Home Assistant**.
4. Enter your Sinum account credentials and cloud device ID (`uid`).

### License and Copyright

- This integration is licensed under a **Source-Available License (Non-Commercial & Modification Restricted)** — Copyright © 2026 **Łukasz Kusiński**. All rights reserved. Free for personal, non-commercial use with Home Assistant. Commercial use and public distribution of modified versions/forks are strictly prohibited without prior express written consent. See [LICENSE](LICENSE).
- **Sinum** and **TECH Sterowniki** are registered trademarks of **TECH Sterowniki Sp. z o.o.**

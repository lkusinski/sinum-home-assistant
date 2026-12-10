# Audyt diagnostyki urządzeń w Home Assistant

Data: 2026-12-10. Lab: `sinum_lite` 1.24.0, integracja 1.30.0, tryb auto-local.

## Zasięg, bateria, wersja oprogramowania

| Grupa | Urządzenia | `signal` w centrali | `battery` w centrali | Encje HA | Wersja softu |
|---|---:|---|---|---|---|
| WTP (w tym siłownik G-X) | 26 | 26/26 | 5 (R8x ×3, C-2(n), G-X) | `sensor.*_sygnal`, `sensor.*_bateria` | `sw_version` urządzenia + `update` parenta |
| SBUS | 3 | brak pola | brak pola | brak signal/battery (OK) | `sw_version` + `update` parenta |
| System modules | 3 | brak pola | brak pola | brak signal/battery (OK) | `sw_version` + `update` |
| LoRa (mock) | 7 | tak | tak | entity `sensor`/`binary_sensor` | `sw_version` |
| Modbus (mock) | 5 | brak pola | brak pola | sensory odczytowe/sterowanie | `sw_version` |

Wnioski:

- Wszystkie WTP z polem `signal` mają encję zasięgu; wszystkie z polem `battery`
  mają encję baterii. Brak encji dla urządzeń, które nie raportują pola.
- Parenty WTP 6/8/10 mają własne `battery`/`signal`, ale ich dzieci (R8x/C-2(n)/
  G-X) mają te same dane; integracja nie duplikuje ich na parentcie.
- SBUS i system modules nie raportują `signal`/`battery` w API — brak encji
  jest poprawny.
- Wersja softu jest widoczna jako `sw_version` urządzenia oraz w encji
  `update` (installed/latest).

## Aktualizacje oprogramowania

- Centrala: panel SBUS `CP-04Cm v2.6.5` → dostępna `2.8.3`, status
  `update_available`; HA pokazuje `update.salon_panel` = `on`.
- WTP parents: wszystkie `up_to_date`; HA pokazuje encje `update`.
- System modules: `S-F730 v1.8.0`, `up_to_date`.

Możliwość instalacji z HA:

- **SBUS, SLink, system modules**: `async_install` wywołuje lokalne API
  `POST /parent-devices/update/{sbus|slink|system-module}` z payloadem
  `{"devices":[{"id":..., "class":"..._parent_device"}]}`. Przetestowane na
  mocku; payload i `in_progress` potwierdzone.
- **WTP**: lokalne API nie ma endpointu update; HA pokazuje wersję, ale
  instalacja musi być wykonana w aplikacji Sinum.
- **Nie uruchamiano aktualizacji prawdziwego panelu SBUS** — wymaga zgody
  właściciela, bo to operacja firmware na sprzęcie.

## Ograniczenia

- `update_details.available_version` dla WTP jest puste; aktualizacje WTP
  wymagają chmury/aplikacji.
- Niektóre urządzenia nie raportują baterii/zasięgu; nie jest to brak encji
  po stronie HA.
- Po aktualizacji firmware urządzenie może chwilowo zniknąć z sieci.

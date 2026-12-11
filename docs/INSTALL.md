# Installation

## Requirements

- Home Assistant **2026.11** or newer.
- A working Sinum hub reachable on the local network (recommended), or the
  Sinum Cloud account that owns it.
- Local: hub address and a local hub account (or an existing integration token).
- Cloud: Sinum e-mail/password and the cloud device ID (`uid`).

## HACS

1. Open **HACS → Integrations**.
2. Open the three-dot menu and select **Custom repositories**.
3. Enter `https://github.com/lkusinski/sinum-home-assistant` and choose
   **Integration**.
4. Search for **Sinum Home Assistant** and install it.
5. Restart Home Assistant.
6. Open **Settings → Devices & Services → Add Integration** and choose
   **Sinum Home Assistant**.

## Manual

1. Copy the `custom_components/sinum_home_assistant` directory into
   `config/custom_components/`.
2. Restart Home Assistant.
3. Add the integration from **Settings → Devices & Services**.

## First setup

Choose one mode:

1. **Local — sign in (recommended)** on the same network: enter the hub address
   and a local hub account. HA creates an integration token and stores only it.
2. **Local — existing token**: enter the hub address and an integration token.
3. **Automatic**: enter both local and cloud credentials; local is preferred,
   cloud is used when local is unavailable, and HA returns to local
   automatically.
4. **Sinum Cloud** (remote hubs): enter the Sinum e-mail/password and cloud
   device ID (`uid`).

The integration creates a hub device, room areas, parent controllers and all
supported entities. Devices added later are detected after a reload; the
radiator actuator is discovered automatically once paired in the hub.

## Updating

- HACS: install the new release and restart Home Assistant.
- Manual: replace the integration directory and restart Home Assistant.

The config entry and entity history are preserved across updates.

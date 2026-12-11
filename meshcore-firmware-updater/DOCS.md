# MeshCore Firmware Updater — Documentation

## What it does

Lists **all official MeshCore USB companion** firmware images from GitHub releases, grouped by **manufacturer → device**, downloads the selected image, and flashes it over USB from Home Assistant OS. You can also upload a firmware file from the **browser** that is viewing the HA UI.

BLE companion images are **not** listed.

## MeshCore auto-pause

meshcore-ha (domain `meshcore`, including MeshCore Chat) holds the USB serial port while connected. There is **no** dedicated disconnect service in the integration.

This addon therefore:

1. Lists MeshCore config entries via Core REST  
   `GET /api/config/config_entries/entry?domain=meshcore`  
   (proxied as `http://supervisor/core/api/...` with `SUPERVISOR_TOKEN`).
2. Disables each **enabled** entry over the Core WebSocket command  
   `config_entries/disable` with `disabled_by: "user"`.  
   That runs `async_unload_entry` → radio `close()` and frees the tty.
3. After flash **success or failure** (if pause ran), re-enables those entries with `disabled_by: null`.

Requires `homeassistant_api: true` in the addon config (ships in 0.1.2+).

UI: toggle **Automatically pause MeshCore during flash** (default **on**). Status lines show “Stopping MeshCore…” and “Restarting MeshCore…”. If pause fails, flashing aborts unless you confirm **force continue**.

## Before every flash

1. Prefer leaving **auto-pause** enabled. Otherwise pause/disable MeshCore yourself.
2. Connect the companion with a **data** USB cable.
3. Attach an **antenna** before any transmit-capable firmware runs.
4. Enter **bootloader mode** if the board does not auto-reset into download mode (Heltec V4: hold PRG → short RST → release PRG). Refresh the port list afterward — the tty path may change.

## Image types

| Kind | Typical file | Effect |
|------|----------------|--------|
| Update | `…_companion_radio_usb-….bin` | App partition only; settings/identity usually kept |
| Merged / recovery | `…-merged.bin` | Written at `0x0`; full image |
| DFU zip | `….zip` | nRF52 serial DFU (best-effort) |
| UF2 / HEX | `….uf2` / `….hex` | Listed in catalog; automatic flash often limited |

**Full chip erase** destroys MeshCore identity. Only enable it when you intentionally want a wipe.

## Flash support matrix

| Method | Used for | Tool |
|--------|----------|------|
| `esptool` | ESP32 / ESP32-S3 / C3 / C6 `.bin` | `esptool` |
| `nrfutil` | nRF52 `.zip` | `adafruit-nrfutil` |
| `uf2` / `hex` | RP2040 UF2, STM32 HEX | Catalog only / manual for now |

Chip and offsets come from per-device metadata (not hard-coded to Heltec V4).

## After flashing

1. Wait for the device to reboot (unplug/replug if needed).
2. With auto-pause, MeshCore is re-enabled automatically; otherwise re-enable it yourself.
3. Confirm the companion reconnects in Home Assistant.

## Options

| Option | Purpose |
|--------|---------|
| Log level | Addon log verbosity |
| GitHub token | Optional; raises GitHub API rate limits for catalog/download |

## Install notes (HAOS)

Copy the `meshcore-firmware-updater` folder into the host **addons** directory, refresh the Add-on Store, install, and start. The addon requests `uart` + `usb` device access and `homeassistant_api` for MeshCore pause/resume. Prefer stable `/dev/serial/by-id/…` paths in the UI.

The image builds from the multi-arch Home Assistant Alpine base `ghcr.io/home-assistant/base:3.24` (amd64 + aarch64). There is no `build.yaml`; Supervisor uses the Dockerfile `BUILD_FROM` default. After updating files under `/addons`, open the addon → **Rebuild** (or uninstall/reinstall) so the new image is built.

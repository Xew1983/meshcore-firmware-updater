# MeshCore Firmware Updater — Documentation

## What it does

Lists **official MeshCore USB companion** firmware images from GitHub releases, grouped by **manufacturer → device**, downloads the selected image, and flashes it over USB from Home Assistant OS.

Also supports:

- **Custom (HA Display)** channel — Heltec V4 OLED USB builds with idle OLED = large unread count or full-screen mail icon + always-on (`AUTO_OFF_MILLIS=0` + `KEEP_DISPLAY_ON_USB`; see below).
- **Local upload** — a firmware file from the browser viewing the HA UI.

BLE companion images are **not** listed.

## Custom (HA Display) channel

Scoped to **Heltec WiFi LoRa 32 V4 (OLED) USB** only (`heltec_v4` / `heltec_v4_companion_radio_usb`). Official catalog remains available for every board.

| Addon option | Purpose |
|--------------|---------|
| `custom_firmware_repo` | GitHub `owner/name` that publishes HA Display releases |
| `custom_firmware_tag_prefix` | Prefer releases whose tags start with this prefix (default `ha-display`) |
| `github_token` | Optional; raises API rate limits for official + custom catalogs |

Assets must match:

`heltec_v4_companion_radio_usb-*-ha-display.bin`

(optional `…-ha-display-merged.bin`). Built by PlatformIO env `heltec_v4_companion_radio_usb_ha` (see repo `patches/heltec-v4-ha-display/` and `.github/workflows/build-heltec-v4-ha-display.yml`).

### Publish / refresh the custom artifact

Custom builds should track the **newest** MeshCore `companion-v*` tag.

1. Ensure GitHub `main` is synced from Origin (`./scripts/sync-github.sh`), or use this public mirror: `Xew1983/meshcore-firmware-updater`.
2. Run Actions → **Build Heltec V4 HA Display** (`workflow_dispatch`, default `meshcore_ref=latest` auto-resolves the newest `companion-vX.Y.Z`).
3. Confirm the release asset name contains `ha-display` (e.g. `heltec_v4_companion_radio_usb-v1.19.0-…-ha-display.bin`).
4. In the HA addon options set `custom_firmware_repo` to `Xew1983/meshcore-firmware-updater` (default from 0.1.4).
5. Update/restart the addon, open the UI → **Custom (HA Display)** → pick the newest version → flash.

**Policy (confirmed with 1.19.0-r3):** every new companion rebuild must keep the OLED idle UI (large unread **or** full-screen mail) and always-on flags (`AUTO_OFF_MILLIS=0` + unconditional `KEEP_DISPLAY_ON_USB`). After publishing a new `ha-display-*` release, **delete older** custom HA Display releases/tags so GitHub keeps **only the latest**.

When a new official companion ships: re-run the workflow. If the overlay no longer applies cleanly, rebase `patches/heltec-v4-ha-display/` onto that tag (update `UPSTREAM_*.txt`), sync GitHub, rebuild, then remove superseded releases.

Local rebuild without Actions: follow `patches/heltec-v4-ha-display/BUILD.md`, then upload the `.bin` via **Local upload** or attach it to a GitHub Release manually.

### Update / rebuild the addon on HAOS

**Store install (recommended):** Add-on Store → ⋮ → **Check for updates** → **Update**. Supervisor rebuilds from the new git version.

**Local `/addons` install:** copy updated files, then open the add-on → **Rebuild**. Prefer switching to the GitHub repository so this copy step is unnecessary.

For the Custom channel, set `custom_firmware_repo` to `Xew1983/meshcore-firmware-updater` (default from 0.1.4) if it was empty.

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

Chip and offsets come from per-device metadata (not hard-coded to Heltec V4 for the official channel).

## After flashing

1. Wait for the device to reboot (unplug/replug if needed).
2. With auto-pause, MeshCore is re-enabled automatically; otherwise re-enable it yourself.
3. Confirm the companion reconnects in Home Assistant.
4. For HA Display builds: CLI `set ha.unread 3` / `set ha.mail 1` should update the OLED; display should stay awake while USB-powered.

## Options

| Option | Purpose |
|--------|---------|
| Log level | Addon log verbosity |
| GitHub token | Optional; raises GitHub API rate limits for catalog/download |
| Custom firmware repo | `owner/name` for Custom (HA Display) releases |
| Custom firmware tag prefix | Prefer matching release tags (default `ha-display`) |

## Install notes (HAOS)

### Recommended — custom repository (Store updates)

1. Settings → Add-ons → Add-on Store → ⋮ → **Repositories**.
2. Add `https://github.com/Xew1983/meshcore-firmware-updater`.
3. Install **MeshCore Firmware Updater**, then Start.
4. Later updates: Store → ⋮ → **Check for updates** → **Update** on the add-on after we bump `config.yaml` `version` on GitHub `main`.

No copy into `/addons` is required. Supervisor clones the GitHub repo and compares add-on versions.

### Legacy — local `/addons` folder

Copy the `meshcore-firmware-updater` folder into the host **addons** directory, refresh the Add-on Store, install, and start. After pulling new files, open the add-on → **Rebuild**. Prefer migrating to the GitHub repository above so updates appear automatically.

### Runtime

The add-on requests `uart` + `usb` device access and `homeassistant_api` for MeshCore pause/resume. Prefer stable `/dev/serial/by-id/…` paths in the UI.

The image builds from the multi-arch Home Assistant Alpine base `ghcr.io/home-assistant/base:3.24` (amd64 + aarch64). There is no `build.yaml`; Supervisor uses the Dockerfile `BUILD_FROM` default.

# MeshCore Firmware Updater

Home Assistant OS addon that downloads official MeshCore **USB companion** firmware and flashes it over USB, flashes **Custom HA Display** builds for Heltec V4 OLED USB, or flashes a `.bin` uploaded from the browser.

## Install on HAOS

### Option A — local add-on folder (recommended for first test)

1. Copy the `meshcore-firmware-updater` folder into `/addons/` on your HAOS host (Samba share **addon_configs** is wrong — use the **addons** share, or Supervisor → Add-on Store → ⋮ → *Folders*).
2. Settings → Add-ons → Add-on Store → ⋮ → **Check for updates** / refresh.
3. Open **MeshCore Firmware Updater** → Install → Start.
4. After pulling a new version into `/addons`, use **Rebuild** so Supervisor rebuilds the image (needed for 0.1.3 Custom channel).
5. Open the Web UI (or enable *Show in sidebar*).
6. Select the USB serial device in the addon options if prompted, or pick the port in the UI.

### Option B — custom repository

1. Settings → Add-ons → Add-on Store → ⋮ → **Repositories**.
2. Add: `https://origin.cursor.com/git/graue-lagune/meshcore-firmware-updater.git`  
   (HA must be able to reach Origin with credentials if the repo is private.)
3. Install **MeshCore Firmware Updater** from the store.

## Usage

1. Leave **Automatically pause MeshCore during flash** enabled (default). The addon disables MeshCore config entries before flash and re-enables them after.
2. Connect the companion via USB; put it in bootloader mode if needed.
3. Choose **Official** (manufacturer → device → version), **Custom (HA Display)** (Heltec V4 OLED USB only), or **Local upload**.
4. Confirm safety checks, then flash. Watch the live log (“Stopping MeshCore…”, flash output, “Restarting MeshCore…”).
5. If auto-pause fails, either fix HA API access / MeshCore state or confirm **force continue**.

## Custom HA Display (Heltec V4)

1. Publish `heltec_v4_companion_radio_usb-*-ha-display.bin` via GitHub Actions workflow **Build Heltec V4 HA Display** (or local build — see `patches/heltec-v4-ha-display/`).
2. Set addon option `custom_firmware_repo` to that GitHub `owner/name`.
3. UI → **Custom (HA Display)** → select version → flash.

## Scope

- Catalog: all official `companion_radio_usb` assets from [meshcore-dev/MeshCore](https://github.com/meshcore-dev/MeshCore) releases (BLE excluded).
- Custom channel: Heltec V4 OLED USB HA Display builds only.
- Serial flash (esptool): ESP32-family `.bin` / `-merged.bin`.
- nRF52 `.zip` DFU: best-effort via `adafruit-nrfutil` when present.
- UF2 / HEX targets: listed in the catalog; automatic USB flash may be limited — see DOCS.md.
- MeshCore pause: HA Core `config_entries/disable` for domain `meshcore` (see DOCS.md).

## License

MIT

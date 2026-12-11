# MeshCore Firmware Updater

Home Assistant OS addon that downloads official MeshCore **USB companion** firmware and flashes it over USB, or flashes a `.bin` uploaded from the browser.

## Install on HAOS

### Option A — local add-on folder (recommended for first test)

1. Copy the `meshcore-firmware-updater` folder into `/addons/` on your HAOS host (Samba share **addon_configs** is wrong — use the **addons** share, or Supervisor → Add-on Store → ⋮ → *Folders*).
2. Settings → Add-ons → Add-on Store → ⋮ → **Check for updates** / refresh.
3. Open **MeshCore Firmware Updater** → Install → Start.
4. If you already had an older copy installed (for example after a failed build on `*-base:3.2.1`), use **Rebuild** so Supervisor pulls `ghcr.io/home-assistant/base:3.24`.
5. Open the Web UI (or enable *Show in sidebar*).
6. Select the USB serial device in the addon options if prompted, or pick the port in the UI.

### Option B — custom repository

1. Settings → Add-ons → Add-on Store → ⋮ → **Repositories**.
2. Add: `https://origin.cursor.com/git/graue-lagune/meshcore-firmware-updater.git`  
   (HA must be able to reach Origin with credentials if the repo is private.)
3. Install **MeshCore Firmware Updater** from the store.

## Usage

1. Pause **MeshCore** / MeshCore Chat so the serial port is free.
2. Connect the companion via USB; put it in bootloader mode if needed.
3. Choose **Manufacturer → Device → Version / image type**, or upload a local `.bin`.
4. Confirm safety checks, then flash. Watch the live log.
5. Re-enable MeshCore after a successful flash.

## Scope

- Catalog: all official `companion_radio_usb` assets from [meshcore-dev/MeshCore](https://github.com/meshcore-dev/MeshCore) releases (BLE excluded).
- Serial flash (esptool): ESP32-family `.bin` / `-merged.bin`.
- nRF52 `.zip` DFU: best-effort via `adafruit-nrfutil` when present.
- UF2 / HEX targets: listed in the catalog; automatic USB flash may be limited — see DOCS.md.

## License

MIT

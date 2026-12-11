# MeshCore Firmware Updater

Home Assistant OS add-on that downloads official MeshCore **USB companion** firmware and flashes it over USB, flashes **Custom HA Display** builds for Heltec V4 OLED USB, or flashes a `.bin` uploaded from the browser.

**Add-on repository (GitHub):** https://github.com/Xew1983/meshcore-firmware-updater

## Install on HAOS (recommended — Add-on Store)

One-time setup. After this, version bumps on GitHub show up as normal Store updates (no more copying into `/addons`).

1. Settings → Add-ons → Add-on Store → ⋮ → **Repositories**.
2. Add: `https://github.com/Xew1983/meshcore-firmware-updater`
3. Close repositories; refresh the Store if needed (**Check for updates**).
4. Find **MeshCore Firmware Updater** → **Install** → **Start**.
5. Open the Web UI (or enable *Show in sidebar*).

Optional My Home Assistant link (opens Repositories on your instance):

[![Open your Home Assistant instance and show the add add-on repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FXew1983%2Fmeshcore-firmware-updater)

### Updates

When we publish a new add-on version (`config.yaml` → `version`) to GitHub `main`, use Add-on Store → ⋮ → **Check for updates**, then **Update** on the add-on. No filesystem copy required.

### Migrating from a local `/addons` install

If you previously copied the folder into `/addons/`:

1. Note any options you set (especially `custom_firmware_repo`).
2. Add the GitHub repository above and install from the Store.
3. Re-apply options, then remove or stop the old local add-on to avoid duplicates.

## Usage

1. Leave **Automatically pause MeshCore during flash** enabled (default). The add-on disables MeshCore config entries before flash and re-enables them after.
2. Connect the companion via USB; put it in bootloader mode if needed.
3. Choose **Official** (manufacturer → device → version), **Custom (HA Display)** (Heltec V4 OLED USB only), or **Local upload**.
4. Confirm safety checks, then flash. Watch the live log (“Stopping MeshCore…”, flash output, “Restarting MeshCore…”).
5. If auto-pause fails, either fix HA API access / MeshCore state or confirm **force continue**.

## Custom HA Display (Heltec V4)

1. Publish `heltec_v4_companion_radio_usb-*-ha-display.bin` via GitHub Actions workflow **Build Heltec V4 HA Display** (default `meshcore_ref=latest` tracks the newest MeshCore `companion-v*` tag; see `patches/heltec-v4-ha-display/`).
2. Set add-on option `custom_firmware_repo` to `Xew1983/meshcore-firmware-updater` (default in 0.1.4+) or your fork.
3. UI → **Custom (HA Display)** → select the newest version → flash.

## Development remotes

| Remote | Role |
|--------|------|
| Origin | Cloud / PR source of truth |
| GitHub | Public mirror + HA Store source |

After updating `main`, push **both** remotes (see `AGENTS.md` and `scripts/sync-github.sh`). HA only sees what is on GitHub.

## Scope

- Catalog: all official `companion_radio_usb` assets from [meshcore-dev/MeshCore](https://github.com/meshcore-dev/MeshCore) releases (BLE excluded).
- Custom channel: Heltec V4 OLED USB HA Display builds only.
- Serial flash (esptool): ESP32-family `.bin` / `-merged.bin`.
- nRF52 `.zip` DFU: best-effort via `adafruit-nrfutil` when present.
- UF2 / HEX targets: listed in the catalog; automatic USB flash may be limited — see DOCS.md.
- MeshCore pause: HA Core `config_entries/disable` for domain `meshcore` (see DOCS.md).

## License

MIT

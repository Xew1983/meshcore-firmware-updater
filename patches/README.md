# Firmware patches (custom channel)

## Heltec V4 OLED USB — HA Display

See [`heltec-v4-ha-display/`](heltec-v4-ha-display/).

| Item | Value |
|------|--------|
| Scope | `heltec_v4_companion_radio_usb` only (OLED) |
| PlatformIO env | `heltec_v4_companion_radio_usb_ha` |
| Upstream pin | `companion-v1.19.0` / `a292187` (rebase when newer) |
| Tracking | Workflow default `meshcore_ref=latest` → newest `companion-v*` |
| Overlay | HA CLI (`ha.unread` / `ha.mail` / `ha.clear`) + OLED idle (large unread **or** full-screen mail) |
| Always-on | `-D AUTO_OFF_MILLIS=0` + `-D KEEP_DISPLAY_ON_USB` (snippet; KEEP alone is a no-op on V4) |
| Releases | Keep **only the latest** `ha-display-*` GitHub Release; delete older ones after each publish |
| Artifact name | `heltec_v4_companion_radio_usb-*-ha-display.bin` |

**Policy:** New companion-v* rebuilds always inherit the idle UI + always-on flags above (confirmed with `ha-display-v1.19.0-r3`).

### Sync from Windows workstation

Historical source of the 1.18 export:

`E:\Test\meshcore-companion-ha-display`

For new companion tags, rebase `patches/heltec-v4-ha-display/` in this repo (regenerate `ha-display-overlay.patch` + `UPSTREAM_*.txt`), then commit and sync GitHub.

### Build / publish

1. Ensure Origin `main` is synced to GitHub (`./scripts/sync-github.sh`).
2. Run GitHub Actions workflow **Build Heltec V4 HA Display** (`meshcore_ref=latest` by default).
3. Set the HA addon option `custom_firmware_repo` to `Xew1983/meshcore-firmware-updater` (or your mirror).
4. In the flasher UI choose **Custom (HA Display)** and flash the newest version.

Do **not** flash Wireless Paper binaries onto Heltec V4.

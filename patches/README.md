# Firmware patches (custom channel)

## Heltec V4 OLED USB — HA Display

See [`heltec-v4-ha-display/`](heltec-v4-ha-display/).

| Item | Value |
|------|--------|
| Scope | `heltec_v4_companion_radio_usb` only (OLED) |
| PlatformIO env | `heltec_v4_companion_radio_usb_ha` |
| Upstream pin | `companion-v1.18.0` / `81dbae5` |
| Overlay | HA CLI (`ha.unread` / `ha.mail` / `ha.clear`) + home UI |
| Always-on | `-D KEEP_DISPLAY_ON_USB` (snippet; not in the git diff) |
| Artifact name | `heltec_v4_companion_radio_usb-*-ha-display.bin` |

### Sync from Windows workstation

Source of truth for patch content:

`E:\Test\meshcore-companion-ha-display`

Re-export / copy into `patches/heltec-v4-ha-display/` (especially `ha-display-overlay.patch` and `platformio-heltec-v4-ha-usb.snippet.ini`), then commit.

### Build / publish

1. Run GitHub Actions workflow **Build Heltec V4 HA Display** (requires this repo mirrored to GitHub, or run the steps in `heltec-v4-ha-display/BUILD.md` locally).
2. Set the HA addon option `custom_firmware_repo` to `owner/name` of the repo that hosts the release.
3. In the flasher UI choose **Custom (HA Display)** and flash.

Do **not** flash Wireless Paper binaries onto Heltec V4.

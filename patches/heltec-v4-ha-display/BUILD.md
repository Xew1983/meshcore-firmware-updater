# Build commands — Heltec V4 USB + HA overlay + always-on

## Prerequisites

- PlatformIO Core (`pio`)
- Python 3
- This export folder (patch + snippet)

## Steps

```bash
git clone https://github.com/meshcore-dev/MeshCore.git
cd MeshCore
git checkout 81dbae592ffad40b4212bc0b37e82b38da08f4bc

git apply /absolute/path/to/heltec-v4-ha-display-patches/ha-display-overlay.patch

# Append env from platformio-heltec-v4-ha-usb.snippet.ini into:
#   variants/heltec_v4/platformio.ini

pio run -e heltec_v4_companion_radio_usb_ha
```

## Outputs

| Artifact | Typical path | Flash |
|----------|--------------|-------|
| App `.bin` | `.pio/build/heltec_v4_companion_radio_usb_ha/firmware.bin` | update @ `0x10000` (esptool) |
| ELF/map | same build dir | debug only |

Optional merged image: follow MeshCore `merge-bin.py` / release pipeline, flash @ `0x0`.

## Flags that matter

- Patch → HA CLI + home UI (unread + mail icon)
- `-D KEEP_DISPLAY_ON_USB` → OLED stays awake while USB-powered
- `-D DISPLAY_CLASS=SSD1306Display` / `-D ENABLE_USB_INTERFACE` → stock V4 USB companion

## Smoke test after flash

1. Pause MeshCore Chat / flash with updater; re-enable.
2. CLI: `set ha.unread 3` → OLED shows MSG count.
3. CLI: `set ha.mail 1` → mail icon.
4. Confirm display does not blank while USB connected (always-on).

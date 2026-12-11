# Build commands — Heltec V4 USB + HA overlay + always-on

## Prerequisites

- PlatformIO Core (`pio`)
- Python 3
- This export folder (patch + snippet)

## Steps

```bash
git clone https://github.com/meshcore-dev/MeshCore.git
cd MeshCore
git checkout companion-v1.19.0
# pin: a2921870ce519bc05db29e1a8aa6d717ba19624c (see UPSTREAM_COMMIT.txt)

git apply /absolute/path/to/heltec-v4-ha-display/ha-display-overlay.patch

# Append env from platformio-heltec-v4-ha-usb.snippet.ini into:
#   variants/heltec_v4/platformio.ini

pio run -e heltec_v4_companion_radio_usb_ha
```

Prefer CI: GitHub Actions → **Build Heltec V4 HA Display** with `meshcore_ref=latest` (default) so the job picks the newest `companion-v*` tag.

## Outputs

| Artifact | Typical path | Flash |
|----------|--------------|-------|
| App `.bin` | `.pio/build/heltec_v4_companion_radio_usb_ha/firmware.bin` | update @ `0x10000` (esptool) |
| ELF/map | same build dir | debug only |

Optional merged image: follow MeshCore `merge-bin.py` / release pipeline, flash @ `0x0`.

## Flags that matter

- Patch → HA CLI + OLED idle UI (large unread **or** full-screen mail)
- `-D AUTO_OFF_MILLIS=0` → disable default 15s blank (fresh prefs)
- `-D KEEP_DISPLAY_ON_USB` → keep refreshing auto-off even if NVS still has a delay (Heltec V4 has no `isExternalPowered`)
- `-D DISPLAY_CLASS=SSD1306Display` / `-D ENABLE_USB_INTERFACE` → stock V4 USB companion

## Smoke test after flash

1. Pause MeshCore Chat / flash with updater; re-enable.
2. CLI: `set ha.unread 3` → OLED shows a large **3** only (no clock/Connected).
3. CLI: `set ha.mail 1` → full-screen mail icon instead of the number.
4. Confirm display does not blank while USB connected (always-on).

## After a new official companion release

1. Try workflow `meshcore_ref=latest` (inherits idle UI + always-on from the snippet/patch).
2. If the overlay fails to apply, rebase (see README), update `UPSTREAM_*.txt`, sync Origin+GitHub, rebuild.
3. Delete older `ha-display-*` GitHub Releases/tags so only the newest custom release remains.

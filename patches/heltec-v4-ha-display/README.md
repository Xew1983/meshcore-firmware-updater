# Heltec V4 HA display patches (export for custom channel)

Exported from local workspace `E:\Test\meshcore-companion-ha-display` for the cloud custom-channel worker. **Do not flash from this folder alone** — rebuild, then publish/upload the resulting `.bin`.

## What this is

Source overlay that adds Home Assistant–driven companion UI state:

| CLI (via meshcore-ha / `CMD_RUN_CLI_COMMAND`) | Effect |
|---|---|
| `set ha.unread N` | Show unread count (`-1` = fall back to mesh offline queue) |
| `get ha.unread` | Read overlay count |
| `set ha.mail 1\|0\|on\|off` | Show / hide mail (Briefkasten) icon |
| `get ha.mail` | `1` or `0` |
| `set ha.clear` | Reset unread overlay + clear mail |

Plus **always-on OLED while USB-powered** via upstream `#ifdef KEEP_DISPLAY_ON_USB` (add `-D KEEP_DISPLAY_ON_USB` to build flags). That flag is **not** in the git diff; it is a compile-time define.

## Upstream base (patch applies to)

- Tag: `companion-v1.18.0` (see `UPSTREAM_DESCRIBE.txt`)
- Commit: `81dbae592ffad40b4212bc0b37e82b38da08f4bc` (`UPSTREAM_COMMIT.txt`)
- Patch file: `ha-display-overlay.patch` (also split under `per-file/`)
- Touched paths (all under `examples/companion_radio/`):
  - `AbstractUITask.h`
  - `MyMesh.cpp` / `MyMesh.h`
  - `ui-new/UITask.cpp` / `UITask.h`
  - `ui-new/icons.h` (mail icon XBM)

## Wireless Paper vs Heltec V4 OLED

| | Wireless Paper (existing local builds) | Heltec V4 OLED (target for this export) |
|---|---|---|
| PlatformIO env | `Heltec_Wireless_Paper_companion_radio_usb` | `heltec_v4_companion_radio_usb` (+ `_ha` snippet) |
| Display class | `E213Display` (E-Ink) | `SSD1306Display` (OLED) |
| HA unread/mail source patch | **Same companion_radio patch** (board-agnostic UI/CLI) | Same patch |
| Always-on | Less relevant for E-Ink | Use `-D KEEP_DISPLAY_ON_USB` (OLED burn-in risk) |
| Local prebuilts | `…Wireless_Paper…-ha1/ha2-*.bin` | Loose `heltec_v4_companion_radio_usb-always-on.bin` (always-on only; may **lack** HA CLI unless rebuilt with this patch) |

**Conclusion:** Reuse the same `ha-display-overlay.patch` for V4. Do **not** flash a Wireless Paper `.bin` onto V4. Rebuild with the V4 env + `KEEP_DISPLAY_ON_USB`.

## Apply + build (Heltec V4 USB)

```bash
git clone https://github.com/meshcore-dev/MeshCore.git
cd MeshCore
git checkout 81dbae592ffad40b4212bc0b37e82b38da08f4bc
# or: git checkout companion-v1.18.0

git apply /path/to/ha-display-overlay.patch
# Prefer a dedicated env — merge flags from platformio-heltec-v4-ha-usb.snippet.ini
# into variants/heltec_v4/platformio.ini

pio run -e heltec_v4_companion_radio_usb_ha
# If you only patched the stock env name:
# pio run -e heltec_v4_companion_radio_usb
```

Artifacts (typical PlatformIO layout):

- App update image: `.pio/build/<env>/firmware.bin` → flash at app offset (often `0x10000`)
- Merged (optional): use MeshCore `merge-bin.py` / esptool merge → flash at `0x0`

Then host the `.bin` on the custom channel or upload via `meshcore-firmware-updater`.

### Rebase onto newer official companion

```bash
git checkout companion-v1.19.0   # example
git apply --3way /path/to/ha-display-overlay.patch
# resolve conflicts in UITask / MyMesh, rebuild V4 env
```

## KEEP_DISPLAY_ON_USB

- Defined in upstream UI code (`ui-new/UITask.cpp` around the `AUTO_OFF_MILLIS` block): while USB-powered, refresh `_auto_off` so the panel does not blank.
- Enable with `-D KEEP_DISPLAY_ON_USB` (see snippet).
- See also `KEEP_DISPLAY_ON_USB_refs.txt`.
- Default `AUTO_OFF_MILLIS` in `ui-new/UITask.cpp` is **15000** (15 s) unless overridden; E-Ink boards often set `AUTO_OFF_MILLIS=0`. V4 OLED uses the 15 s default → `KEEP_DISPLAY_ON_USB` is what keeps the panel awake on USB power.
- Warning: OLED burn-in; upstream comments say opt-in only.

## Related local paths (Windows workstation)

- Repo: `E:\Test\meshcore-companion-ha-display`
- Always-on bin only: `E:\Test\meshcore-companion-ha-display\builds\heltec_v4_companion_radio_usb-always-on.bin`
- Flasher project: `E:\Test\Mash Updater`

## Files in this export

| File | Purpose |
|------|---------|
| `README.md` | This document |
| `ha-display-overlay.patch` | Full unified diff vs base commit |
| `per-file/*.patch` | Same changes, one file each |
| `UPSTREAM_COMMIT.txt` / `UPSTREAM_DESCRIBE.txt` | Pin for `git apply` |
| `platformio-heltec-v4-ha-usb.snippet.ini` | Suggested V4 USB+HA+always-on env |
| `heltec_v4_platformio_excerpt.txt` | Stock V4 companion_usb excerpt |
| `wireless_paper_platformio_excerpt.txt` | Stock Wireless Paper USB excerpt |
| `KEEP_DISPLAY_ON_USB_refs.txt` | Code references |

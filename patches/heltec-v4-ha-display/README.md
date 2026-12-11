# Heltec V4 HA display patches (export for custom channel)

Overlay for MeshCore **companion** firmware that adds Home Assistant–driven OLED UI state. **Do not flash from this folder alone** — rebuild, then publish/upload the resulting `.bin`.

## Policy: always track latest official companion

Custom HA Display builds should target the **newest** `companion-v*` tag on [meshcore-dev/MeshCore](https://github.com/meshcore-dev/MeshCore).

| Mechanism | Behavior |
|-----------|----------|
| Workflow input `meshcore_ref` | Default `latest` → resolves newest `companion-vX.Y.Z` (semver) at build time |
| `UPSTREAM_COMMIT.txt` / `UPSTREAM_DESCRIBE.txt` | Pin for the patch that currently applies cleanly |
| When a new companion ships | Re-run the workflow; if `git apply` fails, rebase this overlay onto the new tag, update the pin files, commit, sync GitHub, rebuild |

Older custom releases (e.g. 1.18.0) may remain on GitHub Releases for rollback; the addon catalog lists them by publish date with the newest first.

## What this is

| CLI (via meshcore-ha / `CMD_RUN_CLI_COMMAND`) | Effect |
|---|---|
| `set ha.unread N` | Show unread count (`-1` = fall back to mesh offline queue) |
| `get ha.unread` | Read overlay count |
| `set ha.mail 1\|0\|on\|off` | Show / hide mail (Briefkasten) icon |
| `get ha.mail` | `1` or `0` |
| `set ha.clear` | Reset unread overlay + clear mail |

Plus **always-on OLED while USB-powered** via upstream `#ifdef KEEP_DISPLAY_ON_USB` (add `-D KEEP_DISPLAY_ON_USB` to build flags). That flag is **not** in the git diff; it is a compile-time define already present in MeshCore `companion-new` UI.

## Upstream base (patch applies to)

- Tag: `companion-v1.19.0` (see `UPSTREAM_DESCRIBE.txt`)
- Commit: `a2921870ce519bc05db29e1a8aa6d717ba19624c` (`UPSTREAM_COMMIT.txt`)
- Patch file: `ha-display-overlay.patch` (also split under `per-file/`)
- Touched paths (MeshCore ≥ 1.19 layout):
  - `src/helpers/MeshEventListener.h`
  - `src/helpers/ui/AbstractUITask.h`
  - `src/helpers/ui/companion-new/UITask.cpp` / `UITask.h` / `icons.h`
  - `examples/companion_radio/MyMesh.cpp` / `MyMesh.h` (`FIRMWARE_VERSION` → `v1.19.0-ha`)

> Note: In 1.18 the UI lived under `examples/companion_radio/ui-new/`. From 1.19 it lives under `src/helpers/ui/companion-new/` and the listener is `MeshEventListener`.

## Wireless Paper vs Heltec V4 OLED

| | Wireless Paper | Heltec V4 OLED (this channel) |
|---|---|---|
| PlatformIO env | board-specific companion USB | `heltec_v4_companion_radio_usb` (+ `_ha` snippet) |
| Display class | E-Ink | `SSD1306Display` (OLED) |
| HA unread/mail source patch | Same overlay idea | This patch |
| Always-on | Less relevant for E-Ink | `-D KEEP_DISPLAY_ON_USB` (OLED burn-in risk) |

**Conclusion:** Rebuild with the V4 `_ha` env. Do **not** flash a Wireless Paper `.bin` onto V4.

## Apply + build (Heltec V4 USB)

```bash
git clone https://github.com/meshcore-dev/MeshCore.git
cd MeshCore
git checkout companion-v1.19.0
# or: git checkout a2921870ce519bc05db29e1a8aa6d717ba19624c

git apply /path/to/ha-display-overlay.patch

# Append env from platformio-heltec-v4-ha-usb.snippet.ini into:
#   variants/heltec_v4/platformio.ini

pio run -e heltec_v4_companion_radio_usb_ha
```

Artifacts:

- App update image: `.pio/build/<env>/firmware.bin` → flash at app offset (often `0x10000`)
- Merged (optional): MeshCore `merge-bin.py` / esptool merge → flash at `0x0`

### Rebase onto a newer official companion

```bash
# After a new companion-v* appears:
git checkout companion-v1.20.0   # example
git apply --3way /path/to/ha-display-overlay.patch
# resolve conflicts in companion-new UITask / MyMesh / MeshEventListener
# regenerate ha-display-overlay.patch + per-file/, update UPSTREAM_*.txt
pio run -e heltec_v4_companion_radio_usb_ha
```

Then commit, `./scripts/sync-github.sh`, and run **Build Heltec V4 HA Display** with `meshcore_ref=latest` (or the new tag).

## KEEP_DISPLAY_ON_USB

- Upstream `companion-new/UITask.cpp`: while USB-powered, refresh `_auto_off` so the panel does not blank.
- Enable with `-D KEEP_DISPLAY_ON_USB` (see snippet).
- Warning: OLED burn-in; upstream comments say opt-in only.

## Files in this export

| File | Purpose |
|------|---------|
| `README.md` | This document |
| `BUILD.md` | Short build recipe |
| `ha-display-overlay.patch` | Full unified diff vs pinned companion |
| `per-file/*.patch` | Same changes, one file each |
| `UPSTREAM_COMMIT.txt` / `UPSTREAM_DESCRIBE.txt` | Pin for clean `git apply` |
| `platformio-heltec-v4-ha-usb.snippet.ini` | V4 USB+HA+always-on env (1.19+ paths) |
| `KEEP_DISPLAY_ON_USB_refs.txt` | Code references |

# Heltec V4 HA display patches (export for custom channel)

Overlay for MeshCore **companion** firmware that adds Home Assistant–driven OLED UI state. **Do not flash from this folder alone** — rebuild, then publish/upload the resulting `.bin`.

## Policy (locked after user confirmation of 1.19.0-r3)

Every future Custom HA Display rebuild **must** inherit:

| Requirement | Detail |
|-------------|--------|
| OLED idle UI | Large unread number **or** full-screen 64×64 mail when `ha.mail` is set — no clock / Connected / title clutter on SSD1306 (&lt;120 px) |
| Always-on | `-D AUTO_OFF_MILLIS=0` **and** `-D KEEP_DISPLAY_ON_USB` (KEEP refreshes `_auto_off` unconditionally; Heltec V4 has no `isExternalPowered`) |
| Upstream tracking | Newest MeshCore `companion-v*` via workflow default `meshcore_ref=latest` |
| Releases | Publish the new build, then **delete older** `ha-display-*` GitHub Releases/tags — keep **only the latest** custom release |

| Mechanism | Behavior |
|-----------|----------|
| Workflow input `meshcore_ref` | Default `latest` → resolves newest `companion-vX.Y.Z` (semver) at build time |
| `UPSTREAM_COMMIT.txt` / `UPSTREAM_DESCRIBE.txt` | Pin for the patch that currently applies cleanly |
| When a new companion ships | Re-run the workflow; if `git apply` fails, rebase this overlay onto the new tag, update the pin files, commit, sync GitHub, rebuild, then remove superseded HA Display releases |

## What this is

| CLI (via meshcore-ha / `CMD_RUN_CLI_COMMAND`) | Effect |
|---|---|
| `set ha.unread N` | OLED idle: large unread number (`-1` = fall back to mesh offline queue) |
| `get ha.unread` | Read overlay count |
| `set ha.mail 1\|0\|on\|off` | OLED idle: full-screen mail icon instead of the number |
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
  - `examples/companion_radio/MyMesh.cpp` / `MyMesh.h` (`FIRMWARE_VERSION` → `v1.19.0-ha3`)

> Note: In 1.18 the UI lived under `examples/companion_radio/ui-new/`. From 1.19 it lives under `src/helpers/ui/companion-new/` and the listener is `MeshEventListener`.

## Wireless Paper vs Heltec V4 OLED

| | Wireless Paper | Heltec V4 OLED (this channel) |
|---|---|---|
| PlatformIO env | board-specific companion USB | `heltec_v4_companion_radio_usb` (+ `_ha` snippet) |
| Display class | E-Ink | `SSD1306Display` (OLED) |
| HA unread/mail source patch | Same overlay idea | This patch |
| Always-on | E-Ink stays readable after blank | `-D AUTO_OFF_MILLIS=0` + fixed `KEEP_DISPLAY_ON_USB` |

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

## Always-on OLED (Heltec V4)

- Stock upstream `#ifdef KEEP_DISPLAY_ON_USB` only refreshes `_auto_off` when `board.isExternalPowered()` is true.
- **Heltec V4 / ESP32Board never override `isExternalPowered()`** (base returns `false`) → KEEP alone is a **no-op** and the OLED still blanks after ~15 s.
- This channel therefore sets **`-D AUTO_OFF_MILLIS=0`** (fresh prefs: `ui_auto_off_delay=0` skips auto-off) **and** `-D KEEP_DISPLAY_ON_USB` with an overlay that refreshes `_auto_off` **unconditionally** (covers devices that already have a non-zero delay in NVS after OTA).
- OLED idle (height < 120): **only** a large unread number, or a full-screen 64×64 mail icon when `ha.mail` is set — no clock / Connected / title clutter. Tall E-Ink (≥120 px) keeps the WP-style MSG + 48×48 mail layout.
- Warning: OLED burn-in; always-on is intentional for this custom USB companion build.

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

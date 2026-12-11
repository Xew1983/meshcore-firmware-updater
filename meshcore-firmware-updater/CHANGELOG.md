# Changelog

## 0.1.8

- Vollständige deutsche Lokalisierung der Ingress-UI (HTML/JS), Status-/Fehlermeldungen und Add-on-Metadaten (`name`, `description`, `panel_title`).
- Nutzerseitige README-/DOCS-Texte und Store-Beschreibung auf Deutsch; technische IDs/Slugs bleiben Englisch.
- Deutsch ist die einzige UI-Sprache (kein Sprachumschalter).

## 0.1.7

- Custom HA Display **1.19.0-r3**: OLED idle home is **only** a large unread count, or a full-screen 64×64 mail icon when HA mail is set (no clock / Connected / WP clutter).
- Always-on unchanged (`AUTO_OFF_MILLIS=0` + unconditional `KEEP_DISPLAY_ON_USB`).
- Firmware marker `v1.19.0-ha3`.

## 0.1.6

- Custom HA Display **1.19.0-r2**: fix OLED always-on (`AUTO_OFF_MILLIS=0` + unconditional `KEEP_DISPLAY_ON_USB`; Heltec V4 has no `isExternalPowered`).
- SSD1306 128×64 home layout for HA unread/mail (16×16 icon); tall E-Ink layout unchanged.
- Firmware marker `v1.19.0-ha2`.

## 0.1.5

- Custom HA Display overlay rebased onto MeshCore **companion-v1.19.0** (`a292187`).
- Build workflow defaults to `meshcore_ref=latest` (auto-detect newest `companion-v*` tag); document rebase policy for future companion releases.
- PlatformIO HA env snippet updated for 1.19+ UI paths (`src/helpers/ui/companion-new`).

## 0.1.4

- Home Assistant Add-on Store packaging: `repository.yaml` and add-on `url` point at the public GitHub repo.
- Document Store install (`https://github.com/Xew1983/meshcore-firmware-updater`); filesystem `/addons` copy no longer required for updates.
- Default `custom_firmware_repo` to `Xew1983/meshcore-firmware-updater`.
- Dual-remote sync helper (`scripts/sync-github.sh`) + agent guidance so Origin and GitHub stay aligned.

## 0.1.3

- Custom (HA Display) firmware channel for **Heltec V4 OLED USB** only (`heltec_v4`).
- Lists versions/assets from a configurable GitHub Releases repo (`custom_firmware_repo` option).
- Expected asset names: `heltec_v4_companion_radio_usb-*-ha-display.bin` (optional `-merged`).
- Flash path reuses official download/esptool + MeshCore auto-pause.
- Repo scaffold: `patches/heltec-v4-ha-display/` (overlay vs companion-v1.18.0) + GitHub Actions workflow `build-heltec-v4-ha-display.yml` (PlatformIO env `heltec_v4_companion_radio_usb_ha` with `-D KEEP_DISPLAY_ON_USB`).

## 0.1.2

- Automatically pause MeshCore / MeshCore Chat before flash and restart afterward (HA config-entry disable via Supervisor Core API).
- UI toggle “Automatically pause MeshCore during flash” (default on) with status “Stopping MeshCore…” / “Restarting MeshCore…”.
- If auto-pause fails, flash aborts unless the user confirms force continue.
- Requires `homeassistant_api: true` (Supervisor token → Core REST + WebSocket).

## 0.1.1

- Fix local Supervisor Docker build: replace nonexistent `*-base:3.2.1` with multi-arch `ghcr.io/home-assistant/base:3.24`.
- Remove deprecated `build.yaml`; base image is set in the Dockerfile (`ARG BUILD_FROM` default).

## 0.1.0

- Initial HAOS addon: official USB companion catalog (manufacturer → device), browser upload, esptool flash with live logs, MeshCore pause/identity safety confirms.

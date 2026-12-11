# MeshCore Firmware-Updater

Home-Assistant-OS-Add-on, das offizielle MeshCore-**USB-Companion**-Firmware herunterlädt und per USB flasht, **Custom-HA-Display**-Builds für Heltec V4 OLED USB flasht oder ein aus dem Browser hochgeladenes `.bin` schreibt.

**Add-on-Repository (GitHub):** https://github.com/Xew1983/meshcore-firmware-updater

## Installation unter HAOS (empfohlen — Add-on-Store)

Einmaliges Setup. Danach erscheinen Versionserhöhungen auf GitHub als normale Store-Updates (kein Kopieren mehr nach `/addons`).

1. Einstellungen → Add-ons → Add-on-Store → ⋮ → **Repositories**.
2. Hinzufügen: `https://github.com/Xew1983/meshcore-firmware-updater`
3. Repositories schließen; Store ggf. aktualisieren (**Auf Updates prüfen**).
4. **MeshCore Firmware-Updater** finden → **Installieren** → **Starten**.
5. Web-UI öffnen (oder *In der Seitenleiste anzeigen* aktivieren).

Optionaler My-Home-Assistant-Link (öffnet Repositories auf Ihrer Instanz):

[![Open your Home Assistant instance and show the add add-on repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FXew1983%2Fmeshcore-firmware-updater)

### Updates

Wenn wir eine neue Add-on-Version (`config.yaml` → `version`) auf GitHub `main` veröffentlichen: Add-on-Store → ⋮ → **Auf Updates prüfen**, danach am Add-on **Aktualisieren**. Kein Dateisystem-Kopieren nötig.

### Migration von einer lokalen `/addons`-Installation

Falls Sie den Ordner zuvor nach `/addons/` kopiert haben:

1. Notieren Sie gesetzte Optionen (besonders `custom_firmware_repo`).
2. GitHub-Repository wie oben hinzufügen und aus dem Store installieren.
3. Optionen erneut setzen, dann das alte lokale Add-on entfernen oder stoppen, um Duplikate zu vermeiden.

## Bedienung

1. **MeshCore während des Flashens automatisch pausieren** eingeschaltet lassen (Standard). Das Add-on deaktiviert MeshCore-Config-Einträge vor dem Flash und aktiviert sie danach wieder.
2. Companion per USB verbinden; bei Bedarf in den Bootloader-Modus versetzen.
3. **Offizielle Version** (Hersteller → Gerät → Version), **Custom (HA Display)** (nur Heltec V4 OLED USB) oder **Lokaler Upload** wählen.
4. Sicherheitschecks bestätigen, dann flashen. Live-Protokoll beobachten („MeshCore wird gestoppt…“, Flash-Ausgabe, „MeshCore wird neu gestartet…“).
5. Schlägt Auto-Pause fehl: HA-API-/MeshCore-Zustand beheben oder **erzwungenes Fortfahren** bestätigen.

## Custom HA Display (Heltec V4)

1. `heltec_v4_companion_radio_usb-*-ha-display.bin` über den GitHub-Actions-Workflow **Build Heltec V4 HA Display** veröffentlichen (Standard `meshcore_ref=latest` folgt dem neuesten MeshCore-`companion-v*`-Tag; siehe `patches/heltec-v4-ha-display/`).
2. Add-on-Option `custom_firmware_repo` auf `Xew1983/meshcore-firmware-updater` setzen (Standard ab 0.1.4) oder auf Ihren Fork.
3. UI → **Custom (HA Display)** → neueste Version wählen → flashen.

## Entwicklungs-Remotes

| Remote | Rolle |
|--------|------|
| Origin | Cloud-/PR-Quelle der Wahrheit |
| GitHub | Öffentlicher Spiegel + HA-Store-Quelle |

Nach Updates an `main` **beide** Remotes pushen (siehe `AGENTS.md` und `scripts/sync-github.sh`). HA sieht nur, was auf GitHub liegt.

## Umfang

- Katalog: alle offiziellen `companion_radio_usb`-Assets aus [meshcore-dev/MeshCore](https://github.com/meshcore-dev/MeshCore)-Releases (BLE ausgeschlossen).
- Custom-Kanal: nur Heltec-V4-OLED-USB-HA-Display-Builds.
- Serielles Flashen (esptool): ESP32-Familie `.bin` / `-merged.bin`.
- nRF52-`.zip`-DFU: best effort über `adafruit-nrfutil`, sofern vorhanden.
- UF2-/HEX-Ziele: im Katalog gelistet; automatisches USB-Flashen kann eingeschränkt sein — siehe DOCS.md.
- MeshCore-Pause: HA-Core `config_entries/disable` für Domain `meshcore` (siehe DOCS.md).

## Lizenz

MIT

# MeshCore Firmware-Updater — Dokumentation

## Was es macht

Listet **offizielle MeshCore-USB-Companion**-Firmware-Images aus GitHub-Releases, gruppiert nach **Hersteller → Gerät**, lädt das gewählte Image herunter und flasht es unter Home Assistant OS per USB.

Zusätzlich unterstützt:

- **Custom (HA Display)**-Kanal — Heltec-V4-OLED-USB-Builds mit Idle-OLED = große Ungelesen-Zahl oder Vollbild-Mail-Icon + Always-on (`AUTO_OFF_MILLIS=0` + `KEEP_DISPLAY_ON_USB`; siehe unten).
- **Lokaler Upload** — eine Firmware-Datei aus dem Browser der HA-Oberfläche.

BLE-Companion-Images werden **nicht** gelistet.

## Custom-(HA-Display)-Kanal

Begrenzt auf **Heltec WiFi LoRa 32 V4 (OLED) USB** (`heltec_v4` / `heltec_v4_companion_radio_usb`). Der offizielle Katalog bleibt für alle Boards verfügbar.

| Add-on-Option | Zweck |
|--------------|---------|
| `custom_firmware_repo` | GitHub-`owner/name`, das HA-Display-Releases veröffentlicht |
| `custom_firmware_tag_prefix` | Releases bevorzugen, deren Tags mit diesem Präfix starten (Standard `ha-display`) |
| `github_token` | Optional; erhöht API-Ratenlimits für offizielle + Custom-Kataloge |

Assets müssen passen auf:

`heltec_v4_companion_radio_usb-*-ha-display.bin`

(optional `…-ha-display-merged.bin`). Gebaut mit PlatformIO-Env `heltec_v4_companion_radio_usb_ha` (siehe Repo `patches/heltec-v4-ha-display/` und `.github/workflows/build-heltec-v4-ha-display.yml`).

### Custom-Artefakt veröffentlichen / aktualisieren

Custom-Builds sollen dem **neuesten** MeshCore-`companion-v*`-Tag folgen.

1. Sicherstellen, dass GitHub `main` von Origin synchron ist (`./scripts/sync-github.sh`), oder diesen öffentlichen Spiegel nutzen: `Xew1983/meshcore-firmware-updater`.
2. Actions → **Build Heltec V4 HA Display** ausführen (`workflow_dispatch`, Standard `meshcore_ref=latest` löst den neuesten `companion-vX.Y.Z` auf).
3. Bestätigen, dass der Release-Asset-Name `ha-display` enthält (z. B. `heltec_v4_companion_radio_usb-v1.19.0-…-ha-display.bin`).
4. In den HA-Add-on-Optionen `custom_firmware_repo` auf `Xew1983/meshcore-firmware-updater` setzen (Standard ab 0.1.4).
5. Add-on aktualisieren/neu starten, UI öffnen → **Custom (HA Display)** → neueste Version wählen → flashen.

**Richtlinie (bestätigt mit 1.19.0-r3):** Jeder neue Companion-Rebuild muss die OLED-Idle-UI (große Ungelesen-Zahl **oder** Vollbild-Mail) und Always-on-Flags (`AUTO_OFF_MILLIS=0` + bedingungsloses `KEEP_DISPLAY_ON_USB`) behalten. Nach Veröffentlichung eines neuen `ha-display-*`-Releases **ältere** Custom-HA-Display-Releases/Tags **löschen**, sodass GitHub **nur das neueste** behält.

Wenn ein neuer offizieller Companion erscheint: Workflow erneut ausführen. Wenn das Overlay nicht mehr sauber passt, `patches/heltec-v4-ha-display/` auf diesen Tag rebasen (`UPSTREAM_*.txt` aktualisieren), GitHub syncen, neu bauen, dann überholte Releases entfernen.

Lokaler Rebuild ohne Actions: `patches/heltec-v4-ha-display/BUILD.md` folgen, dann die `.bin` über **Lokaler Upload** hochladen oder manuell an ein GitHub-Release anhängen.

### Add-on unter HAOS aktualisieren / neu bauen

**Store-Installation (empfohlen):** Add-on-Store → ⋮ → **Auf Updates prüfen** → **Aktualisieren**. Der Supervisor baut aus der neuen Git-Version neu.

**Lokale `/addons`-Installation:** aktualisierte Dateien kopieren, dann Add-on öffnen → **Neu bauen**. Besser auf das GitHub-Repository umstellen, damit dieser Kopierschritt entfällt.

Für den Custom-Kanal `custom_firmware_repo` auf `Xew1983/meshcore-firmware-updater` setzen (Standard ab 0.1.4), falls leer.

## MeshCore-Auto-Pause

meshcore-ha (Domain `meshcore`, einschließlich MeshCore Chat) hält den USB-Seriellport, solange verbunden. Es gibt **keinen** eigenen Disconnect-Service in der Integration.

Dieses Add-on daher:

1. Listet MeshCore-Config-Einträge über Core-REST  
   `GET /api/config/config_entries/entry?domain=meshcore`  
   (proxied als `http://supervisor/core/api/...` mit `SUPERVISOR_TOKEN`).
2. Deaktiviert jeden **aktiven** Eintrag über den Core-WebSocket-Befehl  
   `config_entries/disable` mit `disabled_by: "user"`.  
   Das führt `async_unload_entry` → Radio `close()` aus und gibt die tty frei.
3. Nach Flash-**Erfolg oder Fehler** (falls Pause lief) werden diese Einträge mit `disabled_by: null` wieder aktiviert.

Erfordert `homeassistant_api: true` in der Add-on-Config (ab 0.1.2).

UI: Schalter **MeshCore während des Flashens automatisch pausieren** (Standard **an**). Statuszeilen zeigen „MeshCore wird gestoppt…“ und „MeshCore wird neu gestartet…“. Schlägt die Pause fehl, bricht das Flashen ab, bis Sie **erzwungenes Fortfahren** bestätigen.

## Vor jedem Flash

1. **Auto-Pause** idealerweise eingeschaltet lassen. Sonst MeshCore selbst pausieren/deaktivieren.
2. Companion mit einem **Daten**-USB-Kabel verbinden.
3. **Antenne** anschließen, bevor sendefähige Firmware läuft.
4. In den **Bootloader-Modus** wechseln, falls das Board nicht automatisch in den Download-Modus resetet (Heltec V4: PRG halten → kurz RST → PRG loslassen). Portliste danach aktualisieren — der tty-Pfad kann sich ändern.

## Image-Typen

| Art | Typische Datei | Wirkung |
|------|----------------|--------|
| Update | `…_companion_radio_usb-….bin` | Nur App-Partition; Einstellungen/Identität meist erhalten |
| Merged / Recovery | `…-merged.bin` | Geschrieben bei `0x0`; volles Image |
| DFU-Zip | `….zip` | nRF52-Serien-DFU (best effort) |
| UF2 / HEX | `….uf2` / `….hex` | Im Katalog gelistet; automatisches Flashen oft eingeschränkt |

**Vollständiges Chip-Löschen** zerstört die MeshCore-Identität. Nur aktivieren, wenn Sie absichtlich wipen wollen.

## Flash-Support-Matrix

| Methode | Verwendung | Werkzeug |
|--------|----------|------|
| `esptool` | ESP32 / ESP32-S3 / C3 / C6 `.bin` | `esptool` |
| `nrfutil` | nRF52 `.zip` | `adafruit-nrfutil` |
| `uf2` / `hex` | RP2040 UF2, STM32 HEX | Nur Katalog / vorerst manuell |

Chip und Offsets kommen aus Geräte-Metadaten (für den offiziellen Kanal nicht hart auf Heltec V4 verdrahtet).

## Nach dem Flashen

1. Auf den Neustart des Geräts warten (ggf. aus-/einstecken).
2. Mit Auto-Pause wird MeshCore automatisch wieder aktiviert; sonst selbst wieder aktivieren.
3. Prüfen, ob der Companion in Home Assistant wieder verbunden.
4. Bei HA-Display-Builds: CLI `set ha.unread 3` / `set ha.mail 1` sollte das OLED aktualisieren; Display sollte bei USB-Strom wach bleiben.

## Optionen

| Option | Zweck |
|--------|---------|
| Log level | Add-on-Log-Verbosity |
| GitHub token | Optional; erhöht GitHub-API-Ratenlimits für Katalog/Download |
| Custom firmware repo | `owner/name` für Custom-(HA-Display)-Releases |
| Custom firmware tag prefix | Passende Release-Tags bevorzugen (Standard `ha-display`) |

## Installationshinweise (HAOS)

### Empfohlen — Custom-Repository (Store-Updates)

1. Einstellungen → Add-ons → Add-on-Store → ⋮ → **Repositories**.
2. `https://github.com/Xew1983/meshcore-firmware-updater` hinzufügen.
3. **MeshCore Firmware-Updater** installieren, dann Starten.
4. Spätere Updates: Store → ⋮ → **Auf Updates prüfen** → **Aktualisieren** am Add-on, nachdem wir `config.yaml` `version` auf GitHub `main` erhöhen.

Kein Kopieren nach `/addons` nötig. Der Supervisor klont das GitHub-Repo und vergleicht Add-on-Versionen.

### Legacy — lokaler `/addons`-Ordner

Ordner `meshcore-firmware-updater` in das Host-**addons**-Verzeichnis kopieren, Add-on-Store aktualisieren, installieren und starten. Nach neuen Dateien: Add-on öffnen → **Neu bauen**. Besser auf das GitHub-Repository oben migrieren, damit Updates automatisch erscheinen.

### Laufzeit

Das Add-on verlangt `uart` + `usb` Gerätezugriff und `homeassistant_api` für MeshCore-Pause/Resume. In der UI stabile Pfade `/dev/serial/by-id/…` bevorzugen.

Das Image baut auf der Multi-Arch-Home-Assistant-Alpine-Basis `ghcr.io/home-assistant/base:3.24` (amd64 + aarch64). Es gibt kein `build.yaml`; der Supervisor nutzt den Dockerfile-`BUILD_FROM`-Standard.

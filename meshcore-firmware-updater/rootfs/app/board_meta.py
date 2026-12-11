"""Board metadata for MeshCore USB companion assets.

Maps asset prefix → manufacturer, display name, chip, flash method.
Unknown prefixes fall back to heuristic parsing + conservative flash rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class BoardMeta:
    device_id: str
    manufacturer: str
    display_name: str
    chip: str
    flash_method: str  # esptool | nrfutil | uf2 | hex | unsupported
    app_offset: str = "0x10000"
    merged_offset: str = "0x0"
    notes: str = ""


# Keys are lowercase asset prefixes (everything before _companion_radio_usb).
BOARD_META: dict[str, BoardMeta] = {}


def _add(
    prefix: str,
    manufacturer: str,
    display_name: str,
    chip: str,
    flash_method: str,
    app_offset: str = "0x10000",
    notes: str = "",
) -> None:
    key = prefix.lower()
    BOARD_META[key] = BoardMeta(
        device_id=key,
        manufacturer=manufacturer,
        display_name=display_name,
        chip=chip,
        flash_method=flash_method,
        app_offset=app_offset,
        notes=notes,
    )


# --- Heltec (ESP32 / ESP32-S3 / nRF) ---
_add("Heltec_v2", "Heltec", "WiFi LoRa 32 V2", "esp32", "esptool")
_add("Heltec_v3", "Heltec", "WiFi LoRa 32 V3", "esp32s3", "esptool")
_add("heltec_v4", "Heltec", "WiFi LoRa 32 V4 (OLED)", "esp32s3", "esptool")
_add("heltec_v4_r8", "Heltec", "WiFi LoRa 32 V4.3 / R8 (OLED)", "esp32s3", "esptool")
_add("heltec_v4_tft", "Heltec", "WiFi LoRa 32 V4 (TFT)", "esp32s3", "esptool")
_add("heltec_v4_r8_tft", "Heltec", "WiFi LoRa 32 V4.3 / R8 (TFT)", "esp32s3", "esptool")
_add("Heltec_WSL3", "Heltec", "Wireless Stick Lite V3", "esp32s3", "esptool")
_add("Heltec_Wireless_Paper", "Heltec", "Wireless Paper", "esp32s3", "esptool")
_add("Heltec_E213", "Heltec", "E213 / Wireless Paper class", "esp32s3", "esptool")
_add("Heltec_Wireless_Tracker", "Heltec", "Wireless Tracker", "esp32s3", "esptool")
_add("heltec_tracker_v2", "Heltec", "Tracker V2", "esp32s3", "esptool")
_add("Heltec_ct62", "Heltec", "CT62", "esp32c3", "esptool")
_add("heltec_rc32", "Heltec", "RC32", "esp32s3", "esptool")
_add("heltec_rc32_without_display", "Heltec", "RC32 (no display)", "esp32s3", "esptool")
_add("Heltec_t096", "Heltec", "T096", "nrf52840", "nrfutil")
_add("Heltec_t114", "Heltec", "T114", "nrf52840", "nrfutil")
_add("Heltec_t114_without_display", "Heltec", "T114 (no display)", "nrf52840", "nrfutil")
_add("Heltec_t1", "Heltec", "T1", "nrf52840", "nrfutil")
_add("Heltec_tower_v2", "Heltec", "Tower V2", "nrf52840", "nrfutil")
_add("heltec_rc52", "Heltec", "RC52", "nrf52840", "nrfutil")
_add("heltec_rc52_without_display", "Heltec", "RC52 (no display)", "nrf52840", "nrfutil")
_add("heltec_meshpocket_v2", "Heltec", "MeshPocket V2", "nrf52840", "nrfutil")

# --- LilyGo ---
_add("LilyGo_TDeck", "LilyGo", "T-Deck", "esp32s3", "esptool")
_add("LilyGo_T3S3_sx1262", "LilyGo", "T3-S3 (SX1262)", "esp32s3", "esptool")
_add("LilyGo_T3S3_sx1276", "LilyGo", "T3-S3 (SX1276)", "esp32s3", "esptool")
_add("LilyGo_TBeam_1W", "LilyGo", "T-Beam 1W", "esp32", "esptool")
_add("LilyGo_TLora_V2_1_1_6", "LilyGo", "T-LoRa V2.1-1.6", "esp32", "esptool")
_add("LilyGo_TETH_Elite_sx1262", "LilyGo", "T-ETH Elite (SX1262)", "esp32s3", "esptool")
_add("LilyGo_T-Echo", "LilyGo", "T-Echo", "nrf52840", "nrfutil")
_add("LilyGo_T-Echo_Card", "LilyGo", "T-Echo Card", "nrf52840", "nrfutil")
_add("LilyGo_T-Echo-Lite", "LilyGo", "T-Echo Lite", "nrf52840", "nrfutil")
_add("LilyGo_T-Echo-Lite_non_shell", "LilyGo", "T-Echo Lite (non-shell)", "nrf52840", "nrfutil")
_add(
    "LilyGo_T3_STM32",
    "LilyGo",
    "T3 STM32",
    "stm32",
    "hex",
    notes="STM32 HEX flash is not automated in this addon yet.",
)

# --- RAK / Seeed / others ---
_add("RAK_3112", "RAK", "RAK3112", "esp32s3", "esptool")
_add("RAK_4631", "RAK", "RAK4631", "nrf52840", "nrfutil")
_add("RAK_WisMesh_Tag", "RAK", "WisMesh Tag", "nrf52840", "nrfutil")
_add("RAK_3401", "RAK", "RAK3401", "nrf52840", "nrfutil")
_add("RAK_11310", "RAK", "RAK11310", "rp2040", "uf2")
_add(
    "RAK_3x72",
    "RAK",
    "RAK 3x72",
    "stm32",
    "hex",
    notes="STM32 HEX flash is not automated in this addon yet.",
)

_add("Xiao_S3", "Seeed", "XIAO ESP32S3", "esp32s3", "esptool")
_add("Xiao_S3_WIO", "Seeed", "XIAO S3 WIO", "esp32s3", "esptool")
_add("Xiao_C3", "Seeed", "XIAO ESP32C3", "esp32c3", "esptool")
_add("Xiao_nrf52", "Seeed", "XIAO nRF52840", "nrf52840", "nrfutil")
_add("Xiao_rp2040", "Seeed", "XIAO RP2040", "rp2040", "uf2")
_add("WioTrackerL1", "Seeed", "Wio Tracker L1", "nrf52840", "nrfutil")
_add("WioTrackerL1-1W", "Seeed", "Wio Tracker L1 1W", "nrf52840", "nrfutil")
_add("SenseCap_Solar", "Seeed", "SenseCAP Solar", "nrf52840", "nrfutil")
_add("t1000e", "Seeed", "SenseCAP T1000-E", "nrf52840", "nrfutil")
_add(
    "wio-e5",
    "Seeed",
    "Wio-E5",
    "stm32",
    "hex",
    notes="STM32 HEX flash is not automated in this addon yet.",
)
_add(
    "wio-e5-mini",
    "Seeed",
    "Wio-E5 mini",
    "stm32",
    "hex",
    notes="STM32 HEX flash is not automated in this addon yet.",
)

_add("Ebyte_EoRa-S3", "Ebyte", "EoRa-S3", "esp32s3", "esptool")
_add("Station_G2", "Station", "Station G2", "esp32s3", "esptool")
_add("Station_G3_ESP32", "Station", "Station G3 (ESP32)", "esp32s3", "esptool")
_add("M5Stack_Unit_C6L", "M5Stack", "Unit C6L", "esp32c6", "esptool")
_add("Waveshare_S3_LR1121", "Waveshare", "ESP32-S3 LR1121", "esp32s3", "esptool")
_add("waveshare_rp2040_lora", "Waveshare", "RP2040 LoRa", "rp2040", "uf2")
_add("Meshadventurer_sx1262", "Mesh Adventurer", "Mesh Adventurer (SX1262)", "esp32", "esptool")
_add("Meshadventurer_sx1268", "Mesh Adventurer", "Mesh Adventurer (SX1268)", "esp32", "esptool")
_add("meshnology_w12", "Meshnology", "W12", "esp32s3", "esptool")
_add("ThinkNode_M2", "Elecrow", "ThinkNode M2", "esp32s3", "esptool")
_add("ThinkNode_M5", "Elecrow", "ThinkNode M5", "esp32s3", "esptool")
_add("ThinkNode_M7", "Elecrow", "ThinkNode M7", "esp32s3", "esptool")
_add("ThinkNode_M1", "Elecrow", "ThinkNode M1", "nrf52840", "nrfutil")
_add("ThinkNode_M3", "Elecrow", "ThinkNode M3", "nrf52840", "nrfutil")
_add("ThinkNode_M4", "Elecrow", "ThinkNode M4", "nrf52840", "nrfutil")
_add("ThinkNode_M6", "Elecrow", "ThinkNode M6", "nrf52840", "nrfutil")
_add("ThinkNode_M8", "Elecrow", "ThinkNode M8", "nrf52840", "nrfutil")

_add("GAT562_30S_Mesh_Kit", "GAT562", "30S Mesh Kit", "nrf52840", "nrfutil")
_add("GAT562_Mesh_Tracker_Pro", "GAT562", "Mesh Tracker Pro", "nrf52840", "nrfutil")
_add("KeepteenLT1", "Keepteen", "LT1", "nrf52840", "nrfutil")
_add("MeshTracker_X1", "MeshTracker", "X1", "nrf52840", "nrfutil")
_add("Mesh_pocket", "Mesh Pocket", "Mesh Pocket", "nrf52840", "nrfutil")
_add("Meshtiny", "Meshtiny", "Meshtiny", "nrf52840", "nrfutil")
_add("Minewsemi_me25ls01", "Minewsemi", "ME25LS01", "nrf52840", "nrfutil")
_add("Nano_G2_Ultra", "Nano", "G2 Ultra", "nrf52840", "nrfutil")
_add("ProMicro", "Generic", "Pro Micro nRF52840", "nrf52840", "nrfutil")
_add("R1Neo", "R1Neo", "R1 Neo", "nrf52840", "nrfutil")
_add("muzi_base_duo", "Muzi", "Base Duo", "nrf52840", "nrfutil")
_add("muzi_base_uno", "Muzi", "Base Uno", "nrf52840", "nrfutil")
_add("PicoW", "Raspberry Pi", "Pico W", "rp2040", "uf2")
_add("Pico2W", "Raspberry Pi", "Pico 2 W", "rp2350", "uf2")
_add(
    "Tiny_Relay",
    "Tiny Relay",
    "Tiny Relay",
    "stm32",
    "hex",
    notes="STM32 HEX flash is not automated in this addon yet.",
)
_add(
    "nucleo_wl55jc",
    "ST",
    "Nucleo WL55JC",
    "stm32",
    "hex",
    notes="STM32 HEX flash is not automated in this addon yet.",
)

for p, dbm in (
    ("ikoka_nano_nrf_22dbm", "22 dBm"),
    ("ikoka_nano_nrf_30dbm", "30 dBm"),
    ("ikoka_nano_nrf_33dbm", "33 dBm"),
    ("ikoka_stick_nrf_22dbm", "Stick 22 dBm"),
    ("ikoka_stick_nrf_30dbm", "Stick 30 dBm"),
    ("ikoka_stick_nrf_33dbm", "Stick 33 dBm"),
    ("ikoka_handheld_nrf_e22_30dbm_096", "Handheld E22 30 dBm 0.96\""),
    ("ikoka_handheld_nrf_e22_30dbm_096_rotated", "Handheld E22 30 dBm 0.96\" rotated"),
):
    label = dbm if "Stick" in dbm or "Handheld" in dbm else f"Nano {dbm}"
    _add(p, "Ikoka", label, "nrf52840", "nrfutil")


_MANUFACTURER_HINTS = (
    ("heltec", "Heltec"),
    ("lilygo", "LilyGo"),
    ("rak", "RAK"),  # RAK_, RAK3112, rak11310, …
    ("xiao_", "Seeed"),
    ("wio", "Seeed"),
    ("sensecap", "Seeed"),
    ("t1000", "Seeed"),
    ("ebyte", "Ebyte"),
    ("station_", "Station"),
    ("m5stack", "M5Stack"),
    ("waveshare", "Waveshare"),
    ("meshadventurer", "Mesh Adventurer"),
    ("meshnology", "Meshnology"),
    ("thinknode", "Elecrow"),
    ("gat562", "GAT562"),
    ("ikoka", "Ikoka"),
    ("muzi", "Muzi"),
    ("pico", "Raspberry Pi"),
    ("keepteen", "Keepteen"),
    ("faketec", "Faketec"),
    ("nibble", "Nibble"),
)


# Older release filenames sometimes omit underscores (RAK3112 vs RAK_3112).
PREFIX_ALIASES: dict[str, str] = {
    "rak3112": "rak_3112",
    "rak11310": "rak_11310",
    "rak3x72": "rak_3x72",
    "rak4631": "rak_4631",
    "rak3401": "rak_3401",
}


def parse_prefix(filename: str) -> Optional[str]:
    """Return device prefix from a release asset filename."""
    lower = filename.lower()
    marker = "_companion_radio_usb"
    idx = lower.find(marker)
    if idx <= 0:
        return None
    return filename[:idx]


def normalize_prefix(prefix: str) -> str:
    key = prefix.lower()
    return PREFIX_ALIASES.get(key, key)


def _title_from_prefix(prefix: str) -> str:
    return prefix.replace("_", " ").replace("-", " ").strip()


def _guess_manufacturer(prefix: str) -> str:
    low = prefix.lower()
    for needle, name in _MANUFACTURER_HINTS:
        if low.startswith(needle) or needle in low:
            return name
    # First token heuristic: Heltec_v3 → Heltec
    token = prefix.split("_")[0]
    if token:
        return token[0].upper() + token[1:]
    return "Other"


def _guess_method_and_chip(filename: str) -> tuple[str, str]:
    low = filename.lower()
    if low.endswith(".uf2") or low.endswith(".zip"):
        return "nrf52840", "nrfutil" if low.endswith(".zip") else "uf2"
    if low.endswith(".hex"):
        return "stm32", "hex"
    if "c3" in low:
        return "esp32c3", "esptool"
    if "c6" in low:
        return "esp32c6", "esptool"
    if "rp2040" in low or "pico" in low:
        return "rp2040", "uf2"
    if any(x in low for x in ("nrf", "t-echo", "t114", "t096", "rak_4631", "wis")):
        return "nrf52840", "nrfutil"
    if "v2" in low and "heltec_v2" in low:
        return "esp32", "esptool"
    return "esp32s3", "esptool"


def resolve_board(filename: str) -> BoardMeta:
    prefix = parse_prefix(filename)
    if not prefix:
        chip, method = _guess_method_and_chip(filename)
        return BoardMeta(
            device_id="unknown",
            manufacturer="Other",
            display_name=filename,
            chip=chip,
            flash_method=method,
            notes="Could not parse device prefix from filename.",
        )

    key = normalize_prefix(prefix)
    if key in BOARD_META:
        return BOARD_META[key]

    # Longest-prefix match so heltec_v4_r8_tft wins over heltec_v4.
    matches = [
        k
        for k in BOARD_META
        if key == k or key.startswith(k + "_")
    ]
    if matches:
        best = max(matches, key=len)
        base = BOARD_META[best]
        if key == best:
            return base
        return BoardMeta(
            device_id=key,
            manufacturer=base.manufacturer,
            display_name=_title_from_prefix(prefix),
            chip=base.chip,
            flash_method=base.flash_method,
            app_offset=base.app_offset,
            merged_offset=base.merged_offset,
            notes=base.notes,
        )

    chip, method = _guess_method_and_chip(filename)
    return BoardMeta(
        device_id=key,
        manufacturer=_guess_manufacturer(prefix),
        display_name=_title_from_prefix(prefix),
        chip=chip,
        flash_method=method,
        notes="Inferred from asset name; verify chip before flashing.",
    )


def image_kind(filename: str) -> str:
    low = filename.lower()
    if low.endswith("-merged.bin") or low.endswith("_merged.bin"):
        return "merged"
    if low.endswith(".bin"):
        return "update"
    if low.endswith(".zip"):
        return "dfu_zip"
    if low.endswith(".uf2"):
        return "uf2"
    if low.endswith(".hex"):
        return "hex"
    return "other"


def flashable(meta: BoardMeta, filename: str) -> bool:
    kind = image_kind(filename)
    if meta.flash_method == "esptool" and kind in ("update", "merged"):
        return True
    if meta.flash_method == "nrfutil" and kind == "dfu_zip":
        return True
    return False

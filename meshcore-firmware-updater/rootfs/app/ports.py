"""Serial port discovery."""

from __future__ import annotations

import glob
import os
from typing import Any


def _by_id_entries() -> list[dict[str, Any]]:
    entries = []
    for path in sorted(glob.glob("/dev/serial/by-id/*")):
        try:
            real = os.path.realpath(path)
        except OSError:
            real = path
        entries.append(
            {
                "device": path,
                "realpath": real,
                "description": os.path.basename(path),
                "by_id": True,
            }
        )
    return entries


def list_ports() -> list[dict[str, Any]]:
    ports: list[dict[str, Any]] = []
    seen: set[str] = set()

    for entry in _by_id_entries():
        ports.append(entry)
        seen.add(entry["device"])
        seen.add(entry["realpath"])

    try:
        from serial.tools import list_ports as pyserial_list

        for p in pyserial_list.comports():
            dev = p.device
            if dev in seen:
                continue
            ports.append(
                {
                    "device": dev,
                    "realpath": dev,
                    "description": p.description or p.name or dev,
                    "hwid": getattr(p, "hwid", "") or "",
                    "by_id": False,
                }
            )
            seen.add(dev)
    except Exception:
        # Fallback glob for common Linux USB serial nodes
        for pattern in ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/ttyAMA*"):
            for path in sorted(glob.glob(pattern)):
                if path in seen:
                    continue
                ports.append(
                    {
                        "device": path,
                        "realpath": path,
                        "description": path,
                        "by_id": False,
                    }
                )
                seen.add(path)

    return ports

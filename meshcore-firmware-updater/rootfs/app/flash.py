"""Firmware download cache and flash runners."""

from __future__ import annotations

import asyncio
import hashlib
import os
import re
import shutil
from pathlib import Path
from typing import Any, AsyncIterator, Optional

import httpx

from board_meta import BoardMeta, image_kind, resolve_board

CACHE_DIR = Path(os.environ.get("CACHE_DIR", "/data/firmware-cache"))
UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", "/data/uploads"))


def ensure_dirs() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._+-]+", "_", name)[:200]


async def download_asset(url: str, filename: str) -> Path:
    ensure_dirs()
    dest = CACHE_DIR / _safe_name(filename)
    if dest.exists() and dest.stat().st_size > 0:
        return dest

    tmp = dest.with_suffix(dest.suffix + ".partial")
    headers = {"User-Agent": "meshcore-firmware-updater/0.1"}
    token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    async with httpx.AsyncClient(follow_redirects=True, timeout=120.0) as client:
        async with client.stream("GET", url, headers=headers) as resp:
            resp.raise_for_status()
            with open(tmp, "wb") as f:
                async for chunk in resp.aiter_bytes():
                    f.write(chunk)
    tmp.replace(dest)
    return dest


async def save_upload(filename: str, data: bytes) -> Path:
    ensure_dirs()
    dest = UPLOAD_DIR / _safe_name(filename)
    dest.write_bytes(data)
    return dest


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def plan_flash(
    path: Path,
    meta: Optional[BoardMeta] = None,
    erase: bool = False,
    offset_override: Optional[str] = None,
) -> dict[str, Any]:
    meta = meta or resolve_board(path.name)
    kind = image_kind(path.name)
    method = meta.flash_method

    if method == "esptool" and kind in ("update", "merged"):
        offset = offset_override or (
            meta.merged_offset if kind == "merged" else meta.app_offset
        )
        return {
            "ok": True,
            "method": "esptool",
            "chip": meta.chip,
            "offset": offset,
            "kind": kind,
            "erase": erase,
            "identity_risk": erase or kind == "merged",
            "command_preview": _esptool_cmd("<PORT>", meta.chip, path, offset, erase),
            "notes": meta.notes,
        }

    if method == "nrfutil" and kind == "dfu_zip":
        return {
            "ok": True,
            "method": "nrfutil",
            "chip": meta.chip,
            "kind": kind,
            "erase": False,
            "identity_risk": False,
            "command_preview": [
                "adafruit-nrfutil",
                "dfu",
                "serial",
                "-pkg",
                str(path),
                "-p",
                "<PORT>",
                "-b",
                "115200",
            ],
            "notes": meta.notes or "nRF52 serial DFU via adafruit-nrfutil.",
        }

    return {
        "ok": False,
        "method": method,
        "chip": meta.chip,
        "kind": kind,
        "erase": erase,
        "identity_risk": True,
        "command_preview": [],
        "notes": (
            meta.notes
            or f"Automatic flash not supported for method={method}, kind={kind}. "
            "UF2 devices need mass-storage bootloader mode; HEX needs a dedicated STM32 tool."
        ),
    }


def _esptool_cmd(port: str, chip: str, path: Path, offset: str, erase: bool) -> list[str]:
    # Prefer `esptool` module entry; fall back works the same in PATH
    cmd = [
        "esptool.py",
        "--chip",
        chip,
        "--port",
        port,
        "--baud",
        "460800",
    ]
    if erase:
        # Two-step handled in runner; preview shows erase + write
        return cmd + ["erase_flash"] + ["&&"] + cmd + [
            "write_flash",
            "-z",
            offset,
            str(path),
        ]
    return cmd + ["write_flash", "-z", offset, str(path)]


async def _stream_process(cmd: list[str]) -> AsyncIterator[str]:
    yield f"$ {' '.join(cmd)}\n"
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    assert proc.stdout is not None
    while True:
        line = await proc.stdout.readline()
        if not line:
            break
        yield line.decode(errors="replace")
    code = await proc.wait()
    yield f"\n[exit {code}]\n"
    if code != 0:
        raise RuntimeError(f"Command failed with exit code {code}")


async def run_flash(
    port: str,
    path: Path,
    meta: Optional[BoardMeta] = None,
    erase: bool = False,
    offset_override: Optional[str] = None,
) -> AsyncIterator[str]:
    plan = plan_flash(path, meta=meta, erase=erase, offset_override=offset_override)
    if not plan["ok"]:
        yield f"ERROR: {plan['notes']}\n"
        raise RuntimeError(plan["notes"])

    yield f"Device meta: chip={plan.get('chip')} method={plan['method']} kind={plan['kind']}\n"
    yield f"Image: {path} ({path.stat().st_size} bytes)\n"
    yield f"SHA-256: {file_sha256(path)}\n"
    yield "Serial port must be free (MeshCore auto-pause or manual disable).\n"
    if plan.get("identity_risk"):
        yield "WARNING: Merged image or erase may wipe MeshCore identity / settings.\n"

    if plan["method"] == "esptool":
        chip = plan["chip"]
        offset = plan["offset"]
        esptool = shutil.which("esptool.py") or shutil.which("esptool")
        if not esptool:
            # module invocation
            base = ["python3", "-m", "esptool"]
        else:
            base = [esptool]

        common = base + ["--chip", chip, "--port", port, "--baud", "460800"]
        if erase:
            erase_cmd = common + ["erase_flash"]
            async for line in _stream_process(erase_cmd):
                yield line
        write_cmd = common + ["write_flash", "-z", offset, str(path)]
        async for line in _stream_process(write_cmd):
            yield line
        yield "Flash completed.\n"
        yield "Next: unplug/replug if needed; MeshCore will be restarted if auto-pause ran.\n"
        return

    if plan["method"] == "nrfutil":
        nrf = shutil.which("adafruit-nrfutil")
        if not nrf:
            yield "ERROR: adafruit-nrfutil not found in container.\n"
            raise RuntimeError("adafruit-nrfutil missing")
        cmd = [
            nrf,
            "dfu",
            "serial",
            "-pkg",
            str(path),
            "-p",
            port,
            "-b",
            "115200",
        ]
        async for line in _stream_process(cmd):
            yield line
        yield "DFU completed.\n"
        yield "Next: MeshCore will be restarted if auto-pause ran.\n"
        return

    raise RuntimeError(f"Unsupported flash method: {plan['method']}")

"""MeshCore Firmware Updater — ingress API + static UI."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from board_meta import BoardMeta, resolve_board
from catalog import find_asset, get_catalog
from custom_catalog import CUSTOM_DEVICE_ID, find_custom_asset, get_custom_catalog
from flash import download_asset, ensure_dirs, plan_flash, run_flash, save_upload
from ha_meshcore import pause_meshcore, resume_meshcore, supervisor_token
from ports import list_ports

STATIC_DIR = Path(__file__).parent / "static"
APP_VERSION = "0.1.3"

app = FastAPI(title="MeshCore Firmware Updater", version=APP_VERSION)
ensure_dirs()


class FlashRequest(BaseModel):
    port: str = Field(..., min_length=1)
    source: str = Field(..., pattern="^(official|custom|upload)$")
    # official / custom
    manufacturer: Optional[str] = None
    device_id: Optional[str] = None
    tag: Optional[str] = None
    asset_name: Optional[str] = None
    # upload
    upload_path: Optional[str] = None
    erase: bool = False
    offset_override: Optional[str] = None
    confirm_pause_meshcore: bool = False
    confirm_identity_risk: bool = False
    confirm_antenna: bool = False
    auto_pause_meshcore: bool = True
    force_continue_without_pause: bool = False


@app.get("/api/health")
async def health() -> dict[str, Any]:
    from custom_catalog import custom_repo

    return {
        "ok": True,
        "service": "meshcore-firmware-updater",
        "version": APP_VERSION,
        "ha_token_present": bool(supervisor_token()),
        "custom_firmware_repo": custom_repo() or None,
        "custom_device_id": CUSTOM_DEVICE_ID,
    }


@app.get("/api/meshcore/status")
async def meshcore_status() -> dict[str, Any]:
    """Best-effort MeshCore entry listing for the UI."""
    from ha_meshcore import list_meshcore_entries

    if not supervisor_token():
        return {
            "ok": False,
            "ha_available": False,
            "message": "Supervisor token missing (homeassistant_api required).",
            "entries": [],
        }
    try:
        entries = await list_meshcore_entries()
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "ha_available": True,
            "message": str(exc),
            "entries": [],
        }
    slim = [
        {
            "entry_id": e.get("entry_id"),
            "title": e.get("title"),
            "domain": e.get("domain"),
            "disabled_by": e.get("disabled_by"),
            "state": e.get("state"),
        }
        for e in entries
    ]
    return {
        "ok": True,
        "ha_available": True,
        "message": f"{len(slim)} MeshCore entry(ies)",
        "entries": slim,
    }


@app.get("/api/ports")
async def api_ports() -> dict[str, Any]:
    return {"ports": list_ports()}


@app.get("/api/catalog")
async def api_catalog(refresh: bool = False) -> dict[str, Any]:
    try:
        tree = await get_catalog(force=refresh)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"GitHub catalog failed: {exc}") from exc
    return tree


@app.get("/api/catalog/custom")
async def api_custom_catalog(refresh: bool = False) -> dict[str, Any]:
    """Heltec V4 OLED USB HA Display channel (GitHub Releases of custom_firmware_repo)."""
    try:
        tree = await get_custom_catalog(force=refresh)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502,
            detail=f"Custom HA Display catalog failed: {exc}",
        ) from exc
    return tree


@app.post("/api/upload")
async def api_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    name = file.filename or "firmware.bin"
    lower = name.lower()
    if not any(lower.endswith(ext) for ext in (".bin", ".zip", ".uf2", ".hex")):
        raise HTTPException(status_code=400, detail="Only .bin / .zip / .uf2 / .hex allowed")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty upload")
    if len(data) > 32 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 32 MiB)")
    path = await save_upload(name, data)
    meta = resolve_board(name)
    plan = plan_flash(path, meta=meta)
    return {
        "path": str(path),
        "name": name,
        "size": len(data),
        "meta": {
            "manufacturer": meta.manufacturer,
            "device_id": meta.device_id,
            "display_name": meta.display_name,
            "chip": meta.chip,
            "flash_method": meta.flash_method,
            "notes": meta.notes,
        },
        "plan": plan,
    }


@app.post("/api/plan")
async def api_plan(req: FlashRequest) -> dict[str, Any]:
    path, meta = await _resolve_image(req)
    plan = plan_flash(path, meta=meta, erase=req.erase, offset_override=req.offset_override)
    return {"path": str(path), "meta": meta.__dict__, "plan": plan}


def _meta_from_device(manufacturer: str, device: dict) -> BoardMeta:
    return BoardMeta(
        device_id=device["id"],
        manufacturer=manufacturer,
        display_name=device["name"],
        chip=device["chip"],
        flash_method=device["flash_method"],
        app_offset=device.get("app_offset", "0x10000"),
        merged_offset=device.get("merged_offset", "0x0"),
        notes=device.get("notes", ""),
    )


async def _resolve_image(req: FlashRequest):
    if req.source == "upload":
        if not req.upload_path:
            raise HTTPException(status_code=400, detail="upload_path required")
        path = Path(req.upload_path)
        if not path.exists():
            raise HTTPException(status_code=404, detail="Upload not found")
        # Confine to upload dir
        upload_root = Path(os.environ.get("UPLOAD_DIR", "/data/uploads")).resolve()
        try:
            path.resolve().relative_to(upload_root)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid upload path") from exc
        return path, resolve_board(path.name)

    if req.source == "custom":
        if not all([req.tag, req.asset_name]):
            raise HTTPException(status_code=400, detail="tag and asset_name required for custom channel")
        # Locked scope: Heltec V4 OLED USB only
        device_id = req.device_id or CUSTOM_DEVICE_ID
        if device_id != CUSTOM_DEVICE_ID:
            raise HTTPException(
                status_code=400,
                detail=f"Custom HA Display channel only supports {CUSTOM_DEVICE_ID}",
            )
        tree = await get_custom_catalog()
        hit = find_custom_asset(tree, req.tag, req.asset_name)
        if not hit:
            raise HTTPException(status_code=404, detail="Asset not found in custom HA Display catalog")
        url = hit["asset"]["url"]
        if not url:
            raise HTTPException(status_code=404, detail="Custom asset has no download URL")
        path = await download_asset(url, req.asset_name)
        return path, _meta_from_device(hit["manufacturer"], hit["device"])

    if not all([req.manufacturer, req.device_id, req.tag, req.asset_name]):
        raise HTTPException(status_code=400, detail="manufacturer, device_id, tag, asset_name required")
    tree = await get_catalog()
    hit = find_asset(tree, req.manufacturer, req.device_id, req.tag, req.asset_name)
    if not hit:
        raise HTTPException(status_code=404, detail="Asset not found in catalog")
    url = hit["asset"]["url"]
    path = await download_asset(url, req.asset_name)
    return path, _meta_from_device(hit["manufacturer"], hit["device"])


async def _resume_and_log(ws: WebSocket, paused_ids: list[str], flash_ok: bool) -> None:
    if not paused_ids:
        return
    try:
        await ws.send_json({"type": "status", "message": "Restarting MeshCore…"})
    except Exception:  # noqa: BLE001
        return
    try:
        resume = await resume_meshcore(paused_ids)
        for line in resume.details:
            await ws.send_json({"type": "log", "line": f"[meshcore] {line}\n"})
        await ws.send_json({"type": "log", "line": f"[meshcore] {resume.message}\n"})
        if not resume.ok:
            await ws.send_json(
                {
                    "type": "error",
                    "message": (
                        f"Flash {'succeeded' if flash_ok else 'ended'} but "
                        f"MeshCore restart failed: {resume.message}"
                    ),
                }
            )
    except Exception as exc:  # noqa: BLE001
        try:
            await ws.send_json({"type": "error", "message": f"MeshCore restart failed: {exc}"})
        except Exception:  # noqa: BLE001
            pass


@app.websocket("/api/flash")
async def ws_flash(ws: WebSocket) -> None:
    await ws.accept()
    paused_ids: list[str] = []
    flash_ok = False
    done_sent = False
    try:
        raw = await ws.receive_text()
        data = json.loads(raw)
        req = FlashRequest(**data)

        if not req.auto_pause_meshcore and not req.confirm_pause_meshcore:
            await ws.send_json(
                {
                    "type": "error",
                    "message": "Confirm MeshCore is paused, or enable automatic pause.",
                }
            )
            return

        if not req.confirm_antenna:
            await ws.send_json({"type": "error", "message": "Confirm antenna is attached."})
            return

        path, meta = await _resolve_image(req)
        plan = plan_flash(path, meta=meta, erase=req.erase, offset_override=req.offset_override)
        if plan.get("identity_risk") and not req.confirm_identity_risk:
            await ws.send_json(
                {
                    "type": "error",
                    "message": "Identity risk confirmation required for merged image or erase.",
                }
            )
            return
        if not plan.get("ok"):
            await ws.send_json({"type": "error", "message": plan.get("notes") or "Not flashable"})
            return

        if req.auto_pause_meshcore:
            await ws.send_json({"type": "status", "message": "Stopping MeshCore…"})
            pause = await pause_meshcore()
            # Track any entries already disabled so finally can restore them.
            paused_ids = list(pause.paused_entry_ids)
            for line in pause.details:
                await ws.send_json({"type": "log", "line": f"[meshcore] {line}\n"})
            if not pause.ok:
                await ws.send_json(
                    {
                        "type": "pause_failed",
                        "message": pause.message,
                        "can_force": True,
                    }
                )
                if not req.force_continue_without_pause:
                    await ws.send_json(
                        {
                            "type": "error",
                            "message": (
                                f"Auto-pause failed: {pause.message} "
                                "Confirm force continue to flash anyway."
                            ),
                        }
                    )
                    # finally restores any partial pause, then sends done
                    return
                await ws.send_json(
                    {
                        "type": "log",
                        "line": "[meshcore] Force continue without successful pause.\n",
                    }
                )
                # Do not keep partial disables across a forced flash — restore first.
                if paused_ids:
                    await _resume_and_log(ws, paused_ids, flash_ok=False)
                    paused_ids = []
            else:
                await ws.send_json({"type": "log", "line": f"[meshcore] {pause.message}\n"})
        else:
            await ws.send_json(
                {
                    "type": "log",
                    "line": "[meshcore] Auto-pause off — using manual pause confirmation.\n",
                }
            )

        await ws.send_json({"type": "status", "message": "starting", "plan": plan})

        async for line in run_flash(
            port=req.port,
            path=path,
            meta=meta,
            erase=req.erase,
            offset_override=req.offset_override,
        ):
            await ws.send_json({"type": "log", "line": line})
            await asyncio.sleep(0)

        flash_ok = True
    except WebSocketDisconnect:
        return
    except Exception as exc:  # noqa: BLE001
        try:
            await ws.send_json({"type": "error", "message": str(exc)})
        except Exception:  # noqa: BLE001
            pass
    finally:
        # Always restore MeshCore if we disabled it (success or failure).
        if paused_ids:
            await _resume_and_log(ws, paused_ids, flash_ok)
        if not done_sent:
            try:
                await ws.send_json({"type": "done", "ok": flash_ok})
            except Exception:  # noqa: BLE001
                pass
        try:
            await ws.close()
        except Exception:  # noqa: BLE001
            pass


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

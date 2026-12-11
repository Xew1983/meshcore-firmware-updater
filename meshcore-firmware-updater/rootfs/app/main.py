"""MeshCore Firmware Updater — ingress API + static UI."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from board_meta import resolve_board
from catalog import find_asset, get_catalog
from flash import download_asset, ensure_dirs, plan_flash, run_flash, save_upload
from ports import list_ports

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="MeshCore Firmware Updater", version="0.1.0")
ensure_dirs()


class FlashRequest(BaseModel):
    port: str = Field(..., min_length=1)
    source: str = Field(..., pattern="^(official|upload)$")
    # official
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


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "meshcore-firmware-updater",
        "version": "0.1.0",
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

    if not all([req.manufacturer, req.device_id, req.tag, req.asset_name]):
        raise HTTPException(status_code=400, detail="manufacturer, device_id, tag, asset_name required")
    tree = await get_catalog()
    hit = find_asset(tree, req.manufacturer, req.device_id, req.tag, req.asset_name)
    if not hit:
        raise HTTPException(status_code=404, detail="Asset not found in catalog")
    url = hit["asset"]["url"]
    path = await download_asset(url, req.asset_name)
    meta = resolve_board(req.asset_name)
    # Prefer catalog device metadata
    device = hit["device"]
    from board_meta import BoardMeta

    meta = BoardMeta(
        device_id=device["id"],
        manufacturer=hit["manufacturer"],
        display_name=device["name"],
        chip=device["chip"],
        flash_method=device["flash_method"],
        app_offset=device.get("app_offset", "0x10000"),
        merged_offset=device.get("merged_offset", "0x0"),
        notes=device.get("notes", ""),
    )
    return path, meta


@app.websocket("/api/flash")
async def ws_flash(ws: WebSocket) -> None:
    await ws.accept()
    try:
        raw = await ws.receive_text()
        data = json.loads(raw)
        req = FlashRequest(**data)

        if not req.confirm_pause_meshcore:
            await ws.send_json({"type": "error", "message": "Confirm MeshCore is paused."})
            await ws.close()
            return
        if not req.confirm_antenna:
            await ws.send_json({"type": "error", "message": "Confirm antenna is attached."})
            await ws.close()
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
            await ws.close()
            return
        if not plan.get("ok"):
            await ws.send_json({"type": "error", "message": plan.get("notes") or "Not flashable"})
            await ws.close()
            return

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

        await ws.send_json({"type": "done", "ok": True})
    except WebSocketDisconnect:
        return
    except Exception as exc:  # noqa: BLE001
        try:
            await ws.send_json({"type": "error", "message": str(exc)})
            await ws.send_json({"type": "done", "ok": False})
        except Exception:  # noqa: BLE001
            pass
    finally:
        try:
            await ws.close()
        except Exception:  # noqa: BLE001
            pass


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

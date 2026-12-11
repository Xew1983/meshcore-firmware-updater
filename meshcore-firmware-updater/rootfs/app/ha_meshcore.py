"""Pause/resume MeshCore (meshcore-ha) via Home Assistant Core APIs.

meshcore-ha does not expose a dedicated disconnect service. Disabling its
config entries triggers async_unload_entry → radio.close(), which releases the
USB serial port. MeshCore Chat is the same integration (domain ``meshcore``).

Approach (HAOS addon with ``homeassistant_api: true``):
  - REST  GET  /api/config/config_entries/entry?domain=meshcore
  - WS    config_entries/disable  disabled_by=\"user\" | null
  Proxied through Supervisor as http(s)/ws://supervisor/core/…
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

try:
    import websockets
except ImportError:  # pragma: no cover - uvicorn[standard] ships websockets
    websockets = None  # type: ignore[assignment]

_LOGGER = logging.getLogger(__name__)

MESHCORE_DOMAINS = ("meshcore",)
SETTLE_SECONDS = 2.0


@dataclass
class PauseResult:
    ok: bool
    message: str
    paused_entry_ids: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    details: list[str] = field(default_factory=list)


def supervisor_token() -> Optional[str]:
    return (
        os.environ.get("SUPERVISOR_TOKEN")
        or os.environ.get("HASSIO_TOKEN")
        or ""
    ).strip() or None


def core_http_base() -> str:
    return os.environ.get("HA_CORE_URL", "http://supervisor/core").rstrip("/")


def core_ws_url() -> str:
    base = core_http_base()
    if base.startswith("https://"):
        return "wss://" + base[len("https://") :] + "/websocket"
    if base.startswith("http://"):
        return "ws://" + base[len("http://") :] + "/websocket"
    return "ws://supervisor/core/websocket"


def _auth_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


async def list_meshcore_entries(token: Optional[str] = None) -> list[dict[str, Any]]:
    token = token or supervisor_token()
    if not token:
        raise RuntimeError(
            "No SUPERVISOR_TOKEN/HASSIO_TOKEN — addon needs homeassistant_api "
            "and must run under HAOS Supervisor."
        )
    entries: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=20.0) as client:
        for domain in MESHCORE_DOMAINS:
            url = f"{core_http_base()}/api/config/config_entries/entry"
            resp = await client.get(
                url,
                params={"domain": domain},
                headers=_auth_headers(token),
            )
            if resp.status_code == 401:
                raise RuntimeError(
                    "Home Assistant API unauthorized. Ensure config.yaml has "
                    "homeassistant_api: true and rebuild the addon."
                )
            resp.raise_for_status()
            data = resp.json()
            if isinstance(data, list):
                entries.extend(data)
    return entries


async def _ws_call(token: str, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if websockets is None:
        raise RuntimeError("websockets package missing in addon image")

    url = core_ws_url()
    results: list[dict[str, Any]] = []
    async with websockets.connect(url, open_timeout=15, close_timeout=10) as ws:
        hello = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
        if hello.get("type") != "auth_required":
            raise RuntimeError(f"Unexpected HA websocket hello: {hello}")

        await ws.send(json.dumps({"type": "auth", "access_token": token}))
        auth = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
        if auth.get("type") != "auth_ok":
            raise RuntimeError(
                f"HA websocket auth failed: {auth.get('message') or auth}"
            )

        next_id = 1
        for payload in messages:
            msg = {"id": next_id, **payload}
            next_id += 1
            await ws.send(json.dumps(msg))
            while True:
                raw = json.loads(await asyncio.wait_for(ws.recv(), timeout=60))
                if raw.get("type") == "event":
                    continue
                if raw.get("id") == msg["id"]:
                    results.append(raw)
                    break
                # Ignore unrelated replies
                continue
    return results


async def set_entry_disabled(
    entry_id: str,
    disabled_by: Optional[str],
    token: Optional[str] = None,
) -> dict[str, Any]:
    """disabled_by='user' to pause; None to re-enable."""
    token = token or supervisor_token()
    if not token:
        raise RuntimeError("No SUPERVISOR_TOKEN available")
    replies = await _ws_call(
        token,
        [
            {
                "type": "config_entries/disable",
                "entry_id": entry_id,
                "disabled_by": disabled_by,
            }
        ],
    )
    return replies[0]


async def pause_meshcore() -> PauseResult:
    """Disable enabled meshcore config entries; return ids we disabled."""
    token = supervisor_token()
    if not token:
        return PauseResult(
            ok=False,
            message=(
                "Cannot auto-pause MeshCore: SUPERVISOR_TOKEN missing. "
                "Rebuild with homeassistant_api: true, or pause MeshCore manually."
            ),
        )

    try:
        entries = await list_meshcore_entries(token)
    except Exception as exc:  # noqa: BLE001
        return PauseResult(ok=False, message=f"Failed to list MeshCore entries: {exc}")

    if not entries:
        return PauseResult(
            ok=True,
            message="No MeshCore config entries found — nothing to pause.",
            details=["domain meshcore not configured"],
        )

    paused: list[str] = []
    skipped: list[str] = []
    details: list[str] = []

    for entry in entries:
        entry_id = entry.get("entry_id") or entry.get("entryId")
        title = entry.get("title") or entry_id or "?"
        domain = entry.get("domain") or "meshcore"
        disabled_by = entry.get("disabled_by")
        if not entry_id:
            skipped.append(str(title))
            details.append(f"skip {title}: missing entry_id")
            continue
        if disabled_by:
            skipped.append(entry_id)
            details.append(f"skip {title} ({entry_id}): already disabled_by={disabled_by}")
            continue
        try:
            reply = await set_entry_disabled(entry_id, "user", token=token)
            if not reply.get("success"):
                err = reply.get("error") or reply
                return PauseResult(
                    ok=False,
                    message=f"Failed to disable MeshCore entry {title}: {err}",
                    paused_entry_ids=paused,
                    skipped=skipped,
                    details=details + [f"disable failed for {entry_id}: {err}"],
                )
            paused.append(entry_id)
            details.append(f"disabled {domain}/{title} ({entry_id})")
        except Exception as exc:  # noqa: BLE001
            return PauseResult(
                ok=False,
                message=f"Failed to disable MeshCore entry {title}: {exc}",
                paused_entry_ids=paused,
                skipped=skipped,
                details=details,
            )

    if paused:
        await asyncio.sleep(SETTLE_SECONDS)

    return PauseResult(
        ok=True,
        message=(
            f"Paused {len(paused)} MeshCore entry(ies)."
            if paused
            else "MeshCore entries already disabled — nothing to pause."
        ),
        paused_entry_ids=paused,
        skipped=skipped,
        details=details,
    )


async def resume_meshcore(entry_ids: list[str]) -> PauseResult:
    """Re-enable previously disabled meshcore config entries."""
    if not entry_ids:
        return PauseResult(ok=True, message="Nothing to restart.")

    token = supervisor_token()
    if not token:
        return PauseResult(
            ok=False,
            message="Cannot restart MeshCore: SUPERVISOR_TOKEN missing.",
            paused_entry_ids=entry_ids,
        )

    restored: list[str] = []
    details: list[str] = []
    errors: list[str] = []

    for entry_id in entry_ids:
        try:
            reply = await set_entry_disabled(entry_id, None, token=token)
            if not reply.get("success"):
                err = reply.get("error") or reply
                errors.append(f"{entry_id}: {err}")
                details.append(f"enable failed {entry_id}: {err}")
                continue
            restored.append(entry_id)
            details.append(f"re-enabled {entry_id}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{entry_id}: {exc}")
            details.append(f"enable exception {entry_id}: {exc}")

    if errors:
        return PauseResult(
            ok=False,
            message="Failed to restart some MeshCore entries: " + "; ".join(errors),
            paused_entry_ids=restored,
            details=details,
        )

    return PauseResult(
        ok=True,
        message=f"Restarted {len(restored)} MeshCore entry(ies).",
        paused_entry_ids=restored,
        details=details,
    )

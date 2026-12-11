"""GitHub Releases catalog for MeshCore USB companion firmware."""

from __future__ import annotations

import os
import re
import time
from typing import Any, Optional

import httpx

from board_meta import flashable, image_kind, parse_prefix, resolve_board

GITHUB_API = "https://api.github.com"
REPO = "meshcore-dev/MeshCore"
TAG_RE = re.compile(r"^companion-v[\d.]+", re.I)
USB_MARKER = "companion_radio_usb"
CACHE_TTL_SEC = 900

_cache: dict[str, Any] = {"ts": 0.0, "releases": [], "tree": None}


def _headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "meshcore-firmware-updater/0.1",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


async def _fetch_releases(client: httpx.AsyncClient, pages: int = 5) -> list[dict]:
    releases: list[dict] = []
    for page in range(1, pages + 1):
        r = await client.get(
            f"{GITHUB_API}/repos/{REPO}/releases",
            params={"per_page": 30, "page": page},
            headers=_headers(),
            timeout=45.0,
        )
        r.raise_for_status()
        batch = r.json()
        if not batch:
            break
        for rel in batch:
            tag = rel.get("tag_name") or ""
            if TAG_RE.match(tag):
                releases.append(rel)
        if len(batch) < 30:
            break
    return releases


def _is_usb_companion_asset(name: str) -> bool:
    low = name.lower()
    if USB_MARKER not in low:
        return False
    # Exclude BLE explicitly even if naming is weird
    if "_ble" in low or "companion_radio_ble" in low:
        return False
    return True


def _version_label(tag: str, asset_name: str) -> str:
    # Prefer version embedded in filename: ...-v1.19.0-a292187.bin
    m = re.search(r"-v(\d+\.\d+\.\d+)(?:\.[\w]+)?-([0-9a-f]{7,})", asset_name, re.I)
    if m:
        return f"v{m.group(1)} ({m.group(2)})"
    return tag


def build_tree(releases: list[dict]) -> dict[str, Any]:
    """manufacturer → devices → versions/assets."""
    manufacturers: dict[str, dict[str, Any]] = {}

    for rel in releases:
        tag = rel.get("tag_name") or ""
        published = rel.get("published_at") or ""
        for asset in rel.get("assets") or []:
            name = asset.get("name") or ""
            if not _is_usb_companion_asset(name):
                continue
            prefix = parse_prefix(name)
            if not prefix:
                continue
            meta = resolve_board(name)
            mfr = meta.manufacturer
            device_id = meta.device_id
            kind = image_kind(name)
            # Prefer zip over uf2 for nrf listing as primary flashable; keep both
            entry = manufacturers.setdefault(
                mfr,
                {"id": mfr.lower().replace(" ", "_"), "name": mfr, "devices": {}},
            )
            devices = entry["devices"]
            dev = devices.setdefault(
                device_id,
                {
                    "id": device_id,
                    "name": meta.display_name,
                    "chip": meta.chip,
                    "flash_method": meta.flash_method,
                    "app_offset": meta.app_offset,
                    "merged_offset": meta.merged_offset,
                    "notes": meta.notes,
                    "versions": {},
                },
            )
            # Keep richest metadata if later assets refine it
            ver_key = tag
            version = dev["versions"].setdefault(
                ver_key,
                {
                    "tag": tag,
                    "label": _version_label(tag, name),
                    "published_at": published,
                    "assets": [],
                },
            )
            version["assets"].append(
                {
                    "name": name,
                    "kind": kind,
                    "size": asset.get("size") or 0,
                    "url": asset.get("browser_download_url") or "",
                    "content_type": asset.get("content_type") or "",
                    "flashable": flashable(meta, name),
                    "sha256": None,
                }
            )

    # Sort devices and versions
    result_mfrs = []
    for mfr_name in sorted(manufacturers.keys(), key=str.lower):
        m = manufacturers[mfr_name]
        devices_out = []
        for did in sorted(m["devices"].keys()):
            d = m["devices"][did]
            versions = list(d["versions"].values())
            versions.sort(key=lambda v: v.get("published_at") or "", reverse=True)
            devices_out.append({**d, "versions": versions})
        result_mfrs.append(
            {
                "id": m["id"],
                "name": m["name"],
                "devices": devices_out,
            }
        )

    device_count = sum(len(m["devices"]) for m in result_mfrs)
    return {
        "source": f"https://github.com/{REPO}/releases",
        "filter": "companion_radio_usb only (BLE excluded)",
        "manufacturer_count": len(result_mfrs),
        "device_count": device_count,
        "manufacturers": result_mfrs,
    }


async def get_catalog(force: bool = False) -> dict[str, Any]:
    now = time.time()
    if not force and _cache["tree"] and (now - _cache["ts"] < CACHE_TTL_SEC):
        return _cache["tree"]

    async with httpx.AsyncClient(follow_redirects=True) as client:
        releases = await _fetch_releases(client)
    tree = build_tree(releases)
    _cache["ts"] = now
    _cache["releases"] = releases
    _cache["tree"] = tree
    return tree


def find_asset(tree: dict[str, Any], manufacturer: str, device_id: str, tag: str, asset_name: str) -> Optional[dict]:
    for m in tree.get("manufacturers") or []:
        if m["name"].lower() != manufacturer.lower() and m["id"] != manufacturer:
            continue
        for d in m.get("devices") or []:
            if d["id"] != device_id:
                continue
            for v in d.get("versions") or []:
                if v["tag"] != tag:
                    continue
                for a in v.get("assets") or []:
                    if a["name"] == asset_name:
                        return {
                            "manufacturer": m["name"],
                            "device": d,
                            "version": v,
                            "asset": a,
                        }
    return None

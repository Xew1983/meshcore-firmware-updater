"""Custom / HA Display firmware channel — Heltec V4 OLED USB only."""

from __future__ import annotations

import os
import re
import time
from typing import Any, Optional

import httpx

from board_meta import flashable, image_kind, resolve_board

GITHUB_API = "https://api.github.com"
CACHE_TTL_SEC = 900

# Locked scope: Heltec WiFi LoRa 32 V4 OLED companion USB only.
CUSTOM_DEVICE_ID = "heltec_v4"
CUSTOM_BOARD_PREFIX = "heltec_v4_companion_radio_usb"
HA_DISPLAY_MARKER = "ha-display"

_cache: dict[str, Any] = {"ts": 0.0, "repo": "", "tree": None}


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


def custom_repo() -> str:
    """owner/name from addon option / env. Empty disables the custom channel listing."""
    return (os.environ.get("CUSTOM_FIRMWARE_REPO") or "").strip().strip("/")


def custom_tag_prefix() -> str:
    return (os.environ.get("CUSTOM_FIRMWARE_TAG_PREFIX") or "ha-display").strip()


def _is_custom_heltec_v4_asset(name: str) -> bool:
    low = name.lower()
    if CUSTOM_BOARD_PREFIX not in low:
        return False
    if HA_DISPLAY_MARKER not in low.replace("_", "-"):
        # also accept ha_display spelling
        if "ha_display" not in low and "hadisplay" not in low:
            return False
    if "_ble" in low or "companion_radio_ble" in low:
        return False
    return True


def _version_label(tag: str, asset_name: str) -> str:
    m = re.search(
        r"-v(\d+\.\d+\.\d+)(?:[.-][\w]+)?-?(?:([0-9a-f]{7,}))?.*ha.?display",
        asset_name,
        re.I,
    )
    if m:
        sha = m.group(2)
        return f"v{m.group(1)} HA Display" + (f" ({sha})" if sha else "")
    m2 = re.search(r"-v(\d+\.\d+\.\d+)", asset_name, re.I)
    if m2:
        return f"v{m2.group(1)} HA Display ({tag})"
    return f"{tag} (HA Display)"


async def _fetch_releases(client: httpx.AsyncClient, repo: str, pages: int = 5) -> list[dict]:
    prefix = custom_tag_prefix().lower()
    releases: list[dict] = []
    for page in range(1, pages + 1):
        r = await client.get(
            f"{GITHUB_API}/repos/{repo}/releases",
            params={"per_page": 30, "page": page},
            headers=_headers(),
            timeout=45.0,
        )
        r.raise_for_status()
        batch = r.json()
        if not batch:
            break
        for rel in batch:
            tag = (rel.get("tag_name") or "").strip()
            # Prefer prefix match; still keep releases that carry matching assets.
            if prefix and tag.lower().startswith(prefix):
                releases.append(rel)
            elif any(_is_custom_heltec_v4_asset(a.get("name") or "") for a in (rel.get("assets") or [])):
                releases.append(rel)
        if len(batch) < 30:
            break
    return releases


def build_custom_tree(releases: list[dict], repo: str) -> dict[str, Any]:
    meta = resolve_board(f"{CUSTOM_BOARD_PREFIX}.bin")
    versions: dict[str, Any] = {}

    for rel in releases:
        tag = rel.get("tag_name") or ""
        published = rel.get("published_at") or ""
        for asset in rel.get("assets") or []:
            name = asset.get("name") or ""
            if not _is_custom_heltec_v4_asset(name):
                continue
            kind = image_kind(name)
            ver = versions.setdefault(
                tag,
                {
                    "tag": tag,
                    "label": _version_label(tag, name),
                    "published_at": published,
                    "assets": [],
                },
            )
            # Prefer richer label from filename when available
            ver["label"] = _version_label(tag, name)
            ver["assets"].append(
                {
                    "name": name,
                    "kind": kind,
                    "size": asset.get("size") or 0,
                    "url": asset.get("browser_download_url") or "",
                    "content_type": asset.get("content_type") or "",
                    "flashable": flashable(meta, name),
                    "sha256": None,
                    "channel": "custom_ha_display",
                }
            )

    version_list = list(versions.values())
    version_list.sort(key=lambda v: v.get("published_at") or "", reverse=True)

    device = {
        "id": CUSTOM_DEVICE_ID,
        "name": meta.display_name,
        "chip": meta.chip,
        "flash_method": meta.flash_method,
        "app_offset": meta.app_offset,
        "merged_offset": meta.merged_offset,
        "notes": (
            "Custom HA Display channel: KEEP_DISPLAY_ON_USB + HA unread/mail OLED "
            "overlay when present in the build. Official MeshCore images stay on "
            "the Official channel."
        ),
        "versions": version_list,
    }

    return {
        "channel": "custom_ha_display",
        "source": f"https://github.com/{repo}/releases" if repo else "",
        "repo": repo,
        "filter": f"{CUSTOM_BOARD_PREFIX} + {HA_DISPLAY_MARKER} only",
        "scope": "Heltec V4 OLED companion USB only",
        "configured": bool(repo),
        "device": device,
        "version_count": len(version_list),
        "asset_count": sum(len(v.get("assets") or []) for v in version_list),
    }


async def get_custom_catalog(force: bool = False) -> dict[str, Any]:
    repo = custom_repo()
    now = time.time()
    if (
        not force
        and _cache["tree"]
        and _cache["repo"] == repo
        and (now - _cache["ts"] < CACHE_TTL_SEC)
    ):
        return _cache["tree"]

    if not repo:
        tree = build_custom_tree([], "")
        tree["message"] = (
            "Set addon option custom_firmware_repo (owner/name) to a GitHub "
            "repository that publishes heltec_v4_companion_radio_usb-*-ha-display.bin releases."
        )
        _cache["ts"] = now
        _cache["repo"] = repo
        _cache["tree"] = tree
        return tree

    async with httpx.AsyncClient(follow_redirects=True) as client:
        releases = await _fetch_releases(client, repo)
    tree = build_custom_tree(releases, repo)
    if tree["asset_count"] == 0:
        tree["message"] = (
            f"No HA Display assets found in {repo}. "
            f"Expected names like {CUSTOM_BOARD_PREFIX}-vX.Y.Z-ha-display.bin "
            f"(optional -merged). Publish via the build-heltec-v4-ha-display workflow."
        )
    _cache["ts"] = now
    _cache["repo"] = repo
    _cache["tree"] = tree
    return tree


def find_custom_asset(tree: dict[str, Any], tag: str, asset_name: str) -> Optional[dict]:
    device = tree.get("device") or {}
    if device.get("id") != CUSTOM_DEVICE_ID:
        return None
    for v in device.get("versions") or []:
        if v.get("tag") != tag:
            continue
        for a in v.get("assets") or []:
            if a.get("name") == asset_name:
                return {
                    "manufacturer": "Heltec",
                    "device": device,
                    "version": v,
                    "asset": a,
                    "channel": "custom_ha_display",
                }
    return None

# Agent notes — meshcore-firmware-updater

## Dual remotes (required)

This repo is developed on **Origin** and consumed by Home Assistant from **GitHub**.

| Remote | URL | Purpose |
|--------|-----|---------|
| `origin` | `https://origin.cursor.com/git/graue-lagune/meshcore-firmware-updater.git` | Source of truth for Cloud agents / PRs |
| `github` | `https://github.com/Xew1983/meshcore-firmware-updater` | Public HA add-on store repository |

**Every push that should reach HA users must update both remotes** (at least `main`).

```bash
# After committing on main (or after merging a PR into main):
git push -u origin main
./scripts/sync-github.sh main   # uses GH_TOKEN; never print the token
```

Or configure the `github` remote once and push both:

```bash
git remote add github https://github.com/Xew1983/meshcore-firmware-updater.git
# Prefer tokenized HTTPS for automation (GH_TOKEN), not a printed PAT in shell history.
git push origin main && git push github main
```

Origin cannot trigger GitHub Actions by itself. After syncing `main` to GitHub, run firmware build workflows on GitHub if needed.

## UI language

Addon UI and user-facing texts (ingress HTML/JS, status/errors, `config.yaml` name/description/panel_title, DOCS/README install bits) are **German only**. Keep new user-visible strings in German; technical IDs/slugs stay English.

## HA store updates

Supervisor polls the **GitHub** git repo. Bump `meshcore-firmware-updater/config.yaml` `version`, push to **GitHub `main`**, then users see an update in the Add-on Store (Check for updates).

## Custom HA Display policy

Confirmed with `ha-display-v1.19.0-r3`. Future `companion-v*` rebuilds must keep:

- OLED idle: large unread **or** full-screen mail (no clock/Connected clutter)
- Always-on: `-D AUTO_OFF_MILLIS=0` + unconditional `-D KEEP_DISPLAY_ON_USB`
- Workflow default `meshcore_ref=latest`
- Only the **latest** `ha-display-*` GitHub Release (delete older ones after publish)

Docs live in `patches/heltec-v4-ha-display/` and `meshcore-firmware-updater/DOCS.md`. Addon bump only when runtime/overlay changes — not for this policy note alone.

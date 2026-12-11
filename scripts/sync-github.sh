#!/usr/bin/env bash
# Push the current branch (default: main) from Origin checkout to GitHub.
# Requires GH_TOKEN with repo push scope. Never prints the token.
set -euo pipefail

BRANCH="${1:-main}"
GITHUB_REPO="${GITHUB_REPO:-Xew1983/meshcore-firmware-updater}"
REMOTE_NAME="${GITHUB_REMOTE:-github}"

if [[ -z "${GH_TOKEN:-}" ]]; then
  echo "error: GH_TOKEN is not set" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! git rev-parse --verify "$BRANCH" >/dev/null 2>&1; then
  echo "error: local branch '$BRANCH' not found" >&2
  exit 1
fi

GITHUB_URL="https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPO}.git"

if git remote get-url "$REMOTE_NAME" >/dev/null 2>&1; then
  git remote set-url "$REMOTE_NAME" "$GITHUB_URL"
else
  git remote add "$REMOTE_NAME" "$GITHUB_URL"
fi

# Hide tokenized URL from `git remote -v` dumps in this shell session where possible
echo "Syncing ${BRANCH} → github.com/${GITHUB_REPO} (${REMOTE_NAME})…"
git push "$REMOTE_NAME" "refs/heads/${BRANCH}:refs/heads/${BRANCH}"

LOCAL_SHA="$(git rev-parse --short=12 "$BRANCH")"
echo "OK: GitHub ${BRANCH} @ ${LOCAL_SHA}"

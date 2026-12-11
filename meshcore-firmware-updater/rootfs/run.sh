#!/usr/bin/with-contenv bashio
# ==============================================================================
# MeshCore Firmware Updater entrypoint
# ==============================================================================
set -euo pipefail

bashio::log.info "Starting MeshCore Firmware Updater"

export DATA_DIR="/data"
export CACHE_DIR="${DATA_DIR}/firmware-cache"
export UPLOAD_DIR="${DATA_DIR}/uploads"
export LOG_LEVEL="$(bashio::config 'log_level' 'info')"
export GITHUB_TOKEN="$(bashio::config 'github_token' '')"

mkdir -p "${CACHE_DIR}" "${UPLOAD_DIR}"

cd /app
exec python3 -m uvicorn main:app --host 0.0.0.0 --port 8099 --log-level "${LOG_LEVEL}"

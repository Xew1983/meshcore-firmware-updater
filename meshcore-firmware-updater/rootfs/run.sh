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
export CUSTOM_FIRMWARE_REPO="$(bashio::config 'custom_firmware_repo' '')"
export CUSTOM_FIRMWARE_TAG_PREFIX="$(bashio::config 'custom_firmware_tag_prefix' 'ha-display')"

mkdir -p "${CACHE_DIR}" "${UPLOAD_DIR}"

if [ -n "${CUSTOM_FIRMWARE_REPO}" ]; then
  bashio::log.info "Custom HA Display firmware repo: ${CUSTOM_FIRMWARE_REPO}"
fi

cd /app
exec python3 -m uvicorn main:app --host 0.0.0.0 --port 8099 --log-level "${LOG_LEVEL}"

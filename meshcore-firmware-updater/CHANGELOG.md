# Changelog

## 0.1.1

- Fix local Supervisor Docker build: replace nonexistent `*-base:3.2.1` with multi-arch `ghcr.io/home-assistant/base:3.24`.
- Remove deprecated `build.yaml`; base image is set in the Dockerfile (`ARG BUILD_FROM` default).

## 0.1.0

- Initial HAOS addon: official USB companion catalog (manufacturer → device), browser upload, esptool flash with live logs, MeshCore pause/identity safety confirms.

ARG BUILD_FROM=ghcr.io/home-assistant/base:3.24
FROM ${BUILD_FROM}

ENV LANG=C.UTF-8 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

RUN apk add --no-cache \
        python3 \
        py3-pip \
        py3-pyserial \
        py3-yaml \
        curl \
        ca-certificates \
    && pip3 install --break-system-packages \
        fastapi==0.115.6 \
        "uvicorn[standard]==0.34.0" \
        python-multipart==0.0.20 \
        httpx==0.28.1 \
        websockets==14.1 \
        esptool==4.8.1 \
        adafruit-nrfutil==0.5.3.post16 \
        pyserial==3.5

COPY rootfs /

RUN chmod a+x /run.sh

WORKDIR /app
CMD ["/run.sh"]

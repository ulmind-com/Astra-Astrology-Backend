# syntax=docker/dockerfile:1
#
# Production image for our own server (AWS EC2). Render keeps using the
# root Dockerfile, so nothing here changes the Render deploy.
#
# Build from the repository root:
#   docker compose -f deploy/aws/docker-compose.yml build

# ---------------------------------------------------------------- ephemeris
# NASA JPL DE440 planetary ephemeris (public domain, 1550-2650), checked against
# its published size and our pinned hash. Its own stage, so the download is
# cached and only repeats if this block changes.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS ephemeris
ARG DE440_URL=https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de440.bsp
ARG DE440_SHA256=a4ce9bf9b3282becc9f4b2ac3cebe03a2ae7599981aabd7265fd8482fff7c4b5
RUN mkdir -p /ephemeris \
    && python -c "import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])" \
       "$DE440_URL" /ephemeris/de440.bsp \
    && echo "$DE440_SHA256  /ephemeris/de440.bsp" | sha256sum -c -

# ---------------------------------------------------------------- builder
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

# Compilers for C extensions in our dependencies. Only in this stage.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# ---------------------------------------------------------------- runtime
# Same Python build as the uv image above, so the copied .venv works as is.
FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

# Runtime libraries for OpenCV (libGL) and MediaPipe (libEGL); no compilers.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libegl1 \
    libgl1 \
    libgles2 \
    libgl1-mesa-dri \
    libglib2.0-0 \
    libgomp1 \
    libsm6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app --shell /usr/sbin/nologin app

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=ephemeris /ephemeris/de440.bsp /app/data/ephemeris/de440.bsp
COPY app ./app

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"]

# One process: the 2 GB server cannot hold two copies of the ephemeris,
# MediaPipe and geocoder data. Graceful shutdown lets in-flight requests and
# PDF jobs hand back before the container stops.
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*", \
     "--timeout-graceful-shutdown", "30", \
     "--no-server-header"]

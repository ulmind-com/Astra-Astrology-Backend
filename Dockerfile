# syntax=docker/dockerfile:1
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

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Install build tools (gcc, g++, make, python3-dev) for compiling C extensions in our dependencies,
# plus system C/C++ runtime libraries required by OpenCV (libGL.so.1) and MediaPipe (libEGL.so.1)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    python3-dev \
    libegl1 \
    libgl1 \
    libgles2 \
    libgl1-mesa-dri \
    libglib2.0-0 \
    libgomp1 \
    libsm6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*


WORKDIR /app


# Dependencies first, so edits to app code don't invalidate the layer.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

COPY --from=ephemeris /ephemeris/de440.bsp /app/data/ephemeris/de440.bsp
COPY app ./app

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]

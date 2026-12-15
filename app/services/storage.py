"""Cloudinary media storage."""

import asyncio
from typing import Any

import cloudinary
import cloudinary.uploader
from fastapi import UploadFile
from loguru import logger
from pydantic import BaseModel

from app.core.config import settings
from app.core.exceptions import BadRequestError, ServiceUnavailableError

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/gif",
    "image/heic",
    "image/pjpeg",
}
ALLOWED_DOC_TYPES = {"application/pdf"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/webm"}
ALLOWED_AUDIO_TYPES = {"audio/mpeg", "audio/mp4", "audio/aac", "audio/webm", "audio/ogg"}


class UploadResult(BaseModel):
    url: str
    public_id: str
    resource_type: str
    format: str | None = None
    bytes: int | None = None
    width: int | None = None
    height: int | None = None
    folder: str

    @property
    def secure_url(self) -> str:
        return self.url


def configure_cloudinary() -> None:
    if not settings.cloudinary_configured:
        logger.warning("Cloudinary is not configured — uploads will be rejected.")
        return
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=settings.CLOUDINARY_SECURE,
    )
    logger.success("Cloudinary configured for cloud '{}'.", settings.CLOUDINARY_CLOUD_NAME)


def _require_config() -> None:
    if not settings.cloudinary_configured:
        raise ServiceUnavailableError(
            "File storage is not configured on the server.",
            error_code="storage_not_configured",
        )


def _resource_type_for(content_type: str | None) -> str:
    if content_type in ALLOWED_VIDEO_TYPES or content_type in ALLOWED_AUDIO_TYPES:
        return "video"  # Cloudinary handles audio under the video resource type
    if content_type in ALLOWED_DOC_TYPES:
        return "raw"
    return "image"


async def upload_file(
    file: UploadFile,
    folder: str = "misc",
    *,
    allowed_types: set[str] | None = None,
    public_id: str | None = None,
    tags: list[str] | None = None,
    transformation: list[dict[str, Any]] | None = None,
    image_format: str | None = None,
) -> UploadResult:
    """Validates type and size, then uploads the file to Cloudinary.

    `transformation` is an *incoming* transformation: Cloudinary applies it
    before storing, so the stored asset is the transformed one and the saving
    is real rather than delivery-time only. `image_format` converts the stored
    file (e.g. to webp).
    """
    _require_config()

    raw_content_type = (file.content_type or "").strip().lower()

    # If content_type is missing or generic octet-stream, guess from filename
    if not raw_content_type or raw_content_type == "application/octet-stream":
        import mimetypes

        guessed, _ = mimetypes.guess_type(file.filename or "")
        if guessed:
            raw_content_type = guessed.lower()
            file.content_type = raw_content_type

    # Normalize alternate JPEG mime types
    if raw_content_type in ("image/jpg", "image/pjpeg"):
        raw_content_type = "image/jpeg"
        file.content_type = "image/jpeg"

    allowed = allowed_types or (ALLOWED_IMAGE_TYPES | ALLOWED_DOC_TYPES | ALLOWED_VIDEO_TYPES)
    if "image/jpeg" in allowed:
        allowed = set(allowed) | {"image/jpg", "image/pjpeg"}

    if raw_content_type not in allowed:
        # Check image magic bytes before rejecting mobile uploads
        contents_peek = await file.read(16)
        await file.seek(0)
        if contents_peek.startswith(b"\xff\xd8\xff"):
            raw_content_type = "image/jpeg"
        elif contents_peek.startswith(b"\x89PNG\r\n\x1a\n"):
            raw_content_type = "image/png"
        elif contents_peek.startswith(b"GIF8"):
            raw_content_type = "image/gif"
        elif contents_peek.startswith(b"RIFF") and b"WEBP" in contents_peek:
            raw_content_type = "image/webp"
        file.content_type = raw_content_type

    if raw_content_type not in allowed:
        raise BadRequestError(
            f"Unsupported file type '{file.content_type}'. Allowed: {', '.join(sorted(allowed))}.",
            error_code="unsupported_file_type",
        )

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise BadRequestError(
            f"File is {size_mb:.1f} MB — the limit is {settings.MAX_UPLOAD_SIZE_MB} MB.",
            error_code="file_too_large",
        )
    await file.seek(0)

    folder_path = f"{settings.CLOUDINARY_UPLOAD_FOLDER}/{folder}"
    options: dict[str, Any] = {
        "folder": folder_path,
        "resource_type": _resource_type_for(file.content_type),
        "overwrite": True,
        "unique_filename": public_id is None,
    }
    if public_id:
        options["public_id"] = public_id
    if tags:
        options["tags"] = tags
    if transformation:
        options["transformation"] = transformation
    if image_format:
        options["format"] = image_format

    try:
        response: dict[str, Any] = await asyncio.to_thread(
            cloudinary.uploader.upload, contents, **options
        )
    except Exception as exc:  # noqa: BLE001 - surfaced as a 503 below
        logger.opt(exception=exc).error("Cloudinary upload failed for folder {}", folder_path)
        raise ServiceUnavailableError(
            "Upload failed. Please try again.", error_code="upload_failed"
        )

    return UploadResult(
        url=response["secure_url"],
        public_id=response["public_id"],
        resource_type=response.get("resource_type", "image"),
        format=response.get("format"),
        bytes=response.get("bytes"),
        width=response.get("width"),
        height=response.get("height"),
        folder=folder_path,
    )


async def delete_file(public_id: str, resource_type: str = "image") -> bool:
    _require_config()
    try:
        response = await asyncio.to_thread(
            cloudinary.uploader.destroy, public_id, resource_type=resource_type, invalidate=True
        )
        return response.get("result") == "ok"
    except Exception as exc:  # noqa: BLE001 - deletion failures shouldn't break a request
        logger.opt(exception=exc).warning("Cloudinary delete failed for {}", public_id)
        return False


def extract_public_id_from_url(url: str | None) -> str | None:
    """Extracts Cloudinary public_id from a secure_url for garbage-collection/deletion."""
    if not url or "cloudinary.com" not in url:
        return None
    try:
        import re
        from urllib.parse import urlparse

        path = urlparse(url).path
        match = re.search(r"/upload/(?:v\d+/)?(.*?)(?:\.[a-zA-Z0-9]+)?$", path)
        if match:
            return match.group(1)
    except Exception:
        return None
    return None


async def safe_delete_cloudinary_image(url: str | None) -> bool:
    """Attempts to cleanly purge an image asset from Cloudinary when replaced or deleted."""
    public_id = extract_public_id_from_url(url)
    if not public_id:
        return False
    return await delete_file(public_id, resource_type="image")


PRODUCT_IMAGE_TRANSFORMATION = [
    {"width": 1200, "height": 1200, "crop": "limit"},
    {"quality": "auto:good"},
    {"fetch_format": "auto"},
]


async def upload_product_image(file: UploadFile) -> UploadResult:
    """Uploads a product image with automatic WebP/AVIF compression & bounded dimensions
    to prevent exhausting Cloudinary quota and conserve client bandwidth.
    """
    return await upload_file(
        file,
        folder="products",
        transformation=PRODUCT_IMAGE_TRANSFORMATION,
        image_format="webp",
    )



# ------------------------------------------------------------ private files
#
# Paid reports are stored as `authenticated` raw files: Cloudinary refuses any
# URL for them that we have not signed, so a leaked or guessed link is useless.
# They are fetched by the API (which checks the owner) with a short-lived
# signed URL and streamed to the buyer.

PRIVATE_URL_SECONDS = 120


async def upload_private_pdf(data: bytes, *, public_id: str) -> UploadResult:
    """Stores a PDF privately under `public_id` (overwrites, so retries are safe)."""
    _require_config()
    if not data.startswith(b"%PDF"):
        raise BadRequestError("Not a PDF.", error_code="invalid_file")
    import io

    try:
        result = await asyncio.to_thread(
            cloudinary.uploader.upload,
            io.BytesIO(data),
            resource_type="raw",
            type="authenticated",
            public_id=public_id,
            overwrite=True,
            invalidate=True,
        )
    except Exception as exc:  # noqa: BLE001
        logger.opt(exception=exc).error("Private upload of {} failed", public_id)
        raise ServiceUnavailableError(
            "File storage is unavailable.", error_code="storage_unavailable"
        ) from exc
    return UploadResult(
        url="",  # never public
        public_id=result["public_id"],
        resource_type="raw",
        format=result.get("format"),
        bytes=result.get("bytes"),
        folder=public_id.rsplit("/", 1)[0] if "/" in public_id else "",
    )


async def fetch_private_file(public_id: str) -> bytes:
    """Downloads a private raw file through a signed URL that expires in minutes."""
    _require_config()
    import time

    import cloudinary.utils
    import httpx

    url = cloudinary.utils.private_download_url(
        public_id,
        "",
        resource_type="raw",
        type="authenticated",
        expires_at=int(time.time()) + PRIVATE_URL_SECONDS,
    )
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
            response = await client.get(url)
    except httpx.HTTPError as exc:
        logger.warning("Fetching private file {} failed: {!r}", public_id, exc)
        raise ServiceUnavailableError(
            "The file could not be fetched right now. Please try again.",
            error_code="storage_unavailable",
        ) from exc
    if response.status_code != 200:
        logger.error("Fetching private file {} returned {}", public_id, response.status_code)
        raise ServiceUnavailableError(
            "The file could not be fetched right now. Please try again.",
            error_code="storage_unavailable",
        )
    return response.content

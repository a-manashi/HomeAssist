"""Local catalogue media upload adapter with content-based image validation."""

from __future__ import annotations

import io
import re
import uuid
from pathlib import Path
from urllib.parse import urlparse

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError

_ALLOWED_FORMATS = frozenset({"JPEG", "PNG", "WEBP", "GIF"})
_EXT_BY_FORMAT = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
    "GIF": ".gif",
}
_MIME_BY_FORMAT = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
    "GIF": "image/gif",
}
_SAFE_NAME = re.compile(r"[^a-zA-Z0-9._-]+")


def media_root(settings: Settings | None = None) -> Path:
    cfg = settings or get_settings()
    root = Path(cfg.media_root)
    if not root.is_absolute():
        root = Path.cwd() / root
    return root.resolve()


def ensure_media_dirs(settings: Settings | None = None) -> Path:
    root = media_root(settings)
    catalog = root / "catalog"
    catalog.mkdir(parents=True, exist_ok=True)
    return catalog


def public_media_url(
    path: str | None,
    *,
    settings: Settings | None = None,
) -> str | None:
    """Return a client-resolvable media URL without unsafe string joins.

    Relative stored paths (``/media/catalog/...``) are joined to
    ``MEDIA_PUBLIC_BASE_URL`` when configured; otherwise the relative path is
    returned unchanged for frontends that apply their own media base.
    """
    if path is None:
        return None
    value = path.strip()
    if not value:
        return None
    if value.startswith("http://") or value.startswith("https://"):
        return value
    cfg = settings or get_settings()
    base = (cfg.media_public_base_url or "").rstrip("/")
    relative = value if value.startswith("/") else f"/{value}"
    if not base:
        return relative
    return f"{base}{relative}"


def to_stored_media_path(
    url: str,
    *,
    settings: Settings | None = None,
) -> str:
    """Normalize absolute or relative media URLs to a stored relative path."""
    cfg = settings or get_settings()
    value = url.strip()
    if not value:
        raise AppError("Empty media URL", code="invalid_media_url", status_code=400)
    prefix = (cfg.media_url_prefix or "/media").rstrip("/") or "/media"
    public = (cfg.media_public_base_url or "").rstrip("/")
    if public and value.startswith(f"{public}/"):
        value = value[len(public) :]
    if value.startswith("http://") or value.startswith("https://"):
        parsed = urlparse(value)
        value = parsed.path or ""
    if not value.startswith("/"):
        value = f"/{value}"
    catalog_prefix = f"{prefix}/catalog/"
    if not value.startswith(catalog_prefix):
        raise AppError(
            "Media URL must be a catalogue asset path",
            code="invalid_media_url",
            status_code=400,
        )
    # Reject path traversal segments in stored URLs.
    if ".." in value.split("/"):
        raise AppError(
            "Invalid media URL",
            code="invalid_media_url",
            status_code=400,
        )
    return value


def detect_image_format(data: bytes) -> str:
    """Detect image format from bytes. Raises AppError when invalid."""
    if not data:
        raise AppError("Empty upload", code="empty_upload", status_code=400)
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            fmt = (image.format or "").upper()
    except UnidentifiedImageError as exc:
        raise AppError(
            "File is not a valid image",
            code="invalid_media_content",
            status_code=400,
        ) from exc
    except OSError as exc:
        raise AppError(
            "File is not a valid image",
            code="invalid_media_content",
            status_code=400,
        ) from exc
    if fmt not in _ALLOWED_FORMATS:
        raise AppError(
            "Unsupported image type",
            code="invalid_media_type",
            status_code=400,
        )
    return fmt


async def save_catalog_image(
    upload: UploadFile,
    *,
    settings: Settings | None = None,
) -> str:
    cfg = settings or get_settings()

    raw_name = upload.filename or "upload"
    if ".." in raw_name or "/" in raw_name or "\\" in raw_name:
        raise AppError(
            "Invalid filename",
            code="invalid_filename",
            status_code=400,
        )

    # Bound read to slightly above limit to reject oversized uploads without
    # loading unbounded attacker payloads when Content-Length is absent.
    max_bytes = cfg.media_max_upload_bytes
    data = await upload.read(max_bytes + 1)
    if not data:
        raise AppError("Empty upload", code="empty_upload", status_code=400)
    if len(data) > max_bytes:
        raise AppError(
            "File too large",
            code="upload_too_large",
            status_code=400,
        )

    fmt = detect_image_format(data)
    ext = _EXT_BY_FORMAT[fmt]
    # Declared MIME is informational only; content wins.
    _ = (upload.content_type or "").lower()

    safe = _SAFE_NAME.sub("_", Path(raw_name).name)[:80] or "image"
    safe = f"{Path(safe).stem}{ext}"

    catalog_dir = ensure_media_dirs(cfg)
    filename = f"{uuid.uuid4().hex}_{safe}"
    destination = catalog_dir / filename
    resolved_dest = destination.resolve()
    if not resolved_dest.is_relative_to(catalog_dir.resolve()):
        raise AppError(
            "Invalid upload path",
            code="invalid_filename",
            status_code=400,
        )
    if resolved_dest.exists():
        raise AppError(
            "Upload collision",
            code="upload_conflict",
            status_code=409,
        )
    destination.write_bytes(data)
    prefix = cfg.media_url_prefix.rstrip("/")
    relative = f"{prefix}/catalog/{filename}"
    return relative


def detected_mime_for_format(fmt: str) -> str:
    return _MIME_BY_FORMAT[fmt]

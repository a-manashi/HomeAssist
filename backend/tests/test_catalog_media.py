"""Media upload content validation tests."""

from __future__ import annotations

import io
import random

import pytest
from app.cli.create_superadmin import main as create_superadmin
from app.modules.catalog.media import detect_image_format
from fastapi.testclient import TestClient
from PIL import Image

ADMIN_ORIGIN = "http://localhost:5175"


@pytest.fixture()
def auth_client(client: TestClient, require_integration: None) -> TestClient:
    return client


def _admin_headers(client: TestClient) -> dict[str, str]:
    phone = f"+9198{random.randint(10000000, 99999999)}"
    assert create_superadmin(["--phone", phone, "--name", "Media Admin"]) == 0
    ip = f"203.0.113.{random.randint(20, 200)}"
    headers = {"X-Real-IP": ip}
    req = client.post(
        "/api/v1/auth/otp/request",
        json={"phone_number": phone, "purpose": "admin_login"},
        headers=headers,
    )
    otp = req.json()["data"]["debug_otp"]
    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={"phone_number": phone, "purpose": "admin_login", "otp": otp},
        headers=headers,
    )
    token = verify.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}", "Origin": ADMIN_ORIGIN}


def _image_bytes(fmt: str) -> bytes:
    buf = io.BytesIO()
    image = Image.new("RGB", (8, 8), color=(20, 40, 60))
    save_fmt = "JPEG" if fmt.upper() == "JPG" else fmt.upper()
    image.save(buf, format=save_fmt)
    return buf.getvalue()


def test_detect_valid_formats() -> None:
    for fmt in ("JPEG", "PNG", "WEBP", "GIF"):
        data = _image_bytes(fmt)
        assert detect_image_format(data) == fmt


def test_detect_rejects_arbitrary_bytes() -> None:
    from app.core.exceptions import AppError

    with pytest.raises(AppError) as exc:
        detect_image_format(b"not-an-image")
    assert exc.value.code == "invalid_media_content"


def test_upload_valid_png(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    files = {
        "file": ("shot.png", _image_bytes("PNG"), "image/png"),
    }
    res = auth_client.post(
        "/api/v1/admin/catalog/media",
        headers=headers,
        files=files,
    )
    assert res.status_code == 200, res.text
    url = res.json()["data"]["url"]
    assert url.startswith("/media/catalog/")
    assert url.endswith(".png")


def test_upload_rejects_fake_jpeg_header(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    files = {
        "file": ("evil.jpg", b"MZ-not-jpeg", "image/jpeg"),
    }
    res = auth_client.post(
        "/api/v1/admin/catalog/media",
        headers=headers,
        files=files,
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] in {
        "invalid_media_content",
        "invalid_media_type",
    }


def test_upload_rejects_path_traversal_name(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    files = {
        "file": ("../escape.png", _image_bytes("PNG"), "image/png"),
    }
    res = auth_client.post(
        "/api/v1/admin/catalog/media",
        headers=headers,
        files=files,
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid_filename"


def test_upload_rejects_empty(auth_client: TestClient) -> None:
    headers = _admin_headers(auth_client)
    files = {"file": ("empty.png", b"", "image/png")}
    res = auth_client.post(
        "/api/v1/admin/catalog/media",
        headers=headers,
        files=files,
    )
    assert res.status_code == 400


def test_upload_mime_mismatch_still_uses_content(auth_client: TestClient) -> None:
    """PNG bytes with jpeg Content-Type are accepted; extension follows content."""
    headers = _admin_headers(auth_client)
    files = {
        "file": ("labeled.jpg", _image_bytes("PNG"), "image/jpeg"),
    }
    res = auth_client.post(
        "/api/v1/admin/catalog/media",
        headers=headers,
        files=files,
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["url"].endswith(".png")


def test_public_media_url_joins_base_safely() -> None:
    from app.core.config import get_settings
    from app.modules.catalog.media import public_media_url, to_stored_media_path

    settings = get_settings().model_copy(
        update={
            "media_public_base_url": "http://localhost:8000",
            "media_url_prefix": "/media",
        }
    )
    assert (
        public_media_url("/media/catalog/a.png", settings=settings)
        == "http://localhost:8000/media/catalog/a.png"
    )
    assert (
        public_media_url(
            "http://cdn.example/media/catalog/a.png",
            settings=settings,
        )
        == "http://cdn.example/media/catalog/a.png"
    )
    assert (
        to_stored_media_path(
            "http://localhost:8000/media/catalog/a.png",
            settings=settings,
        )
        == "/media/catalog/a.png"
    )


def test_uploaded_image_is_served_under_catalog_only(
    auth_client: TestClient,
) -> None:
    headers = _admin_headers(auth_client)
    res = auth_client.post(
        "/api/v1/admin/catalog/media",
        headers=headers,
        files={"file": ("shot.png", _image_bytes("PNG"), "image/png")},
    )
    assert res.status_code == 200, res.text
    url = res.json()["data"]["url"]
    served = auth_client.get(url)
    assert served.status_code == 200
    assert served.headers["content-type"].startswith("image/")

    # Parent /media and non-catalogue paths must not be exposed as a tree listing
    # or private-file escape (mount is catalog-only).
    assert auth_client.get("/media/").status_code in {404, 405}
    assert auth_client.get("/media/not-catalog.txt").status_code == 404

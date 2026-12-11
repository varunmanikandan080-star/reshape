from pathlib import Path
from urllib.parse import quote, urljoin

import httpx

from app.config import settings


def _storage_url(path: str) -> str:
    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("Supabase Storage is not configured on the backend.")
    encoded_path = quote(path, safe="/")
    return (
        f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/"
        f"{settings.SUPABASE_STORAGE_BUCKET}/{encoded_path}"
    )


def _storage_headers(content_type: str | None = None) -> dict[str, str]:
    if not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("Supabase Storage is not configured on the backend.")
    headers = {
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
    }
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def upload_model_file(local_path: Path, object_key: str) -> None:
    response = httpx.post(
        _storage_url(object_key),
        headers={
            **_storage_headers("model/gltf-binary"),
            "x-upsert": "true",
        },
        content=local_path.read_bytes(),
        timeout=120,
    )
    response.raise_for_status()


def download_model_file(object_key: str) -> bytes:
    response = httpx.get(
        _storage_url(object_key),
        headers=_storage_headers(),
        timeout=120,
    )
    response.raise_for_status()
    return response.content


def delete_model_file(object_key: str) -> None:
    bucket_url = (
        f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/"
        f"{settings.SUPABASE_STORAGE_BUCKET}"
    )
    response = httpx.delete(
        bucket_url,
        headers=_storage_headers("application/json"),
        json={"prefixes": [object_key]},
        timeout=30,
    )
    response.raise_for_status()


def create_model_signed_url(object_key: str, expires_in: int = 3600) -> str:
    response = httpx.post(
        f"{_storage_url(object_key)}".replace("/object/", "/object/sign/", 1),
        headers=_storage_headers("application/json"),
        json={"expiresIn": expires_in},
        timeout=30,
    )
    response.raise_for_status()
    signed_url = response.json().get("signedURL")
    if not isinstance(signed_url, str) or not signed_url:
        raise RuntimeError("Supabase Storage returned an invalid signed URL.")
    if signed_url.startswith("http://") or signed_url.startswith("https://"):
        return signed_url
    storage_base = f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/"
    return urljoin(storage_base, signed_url.lstrip("/"))

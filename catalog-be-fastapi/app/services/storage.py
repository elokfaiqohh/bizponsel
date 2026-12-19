import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from fastapi import UploadFile

from app.core.config import Settings, get_settings


class StorageService(Protocol):
    def save(self, file: UploadFile, folder: str = "uploads") -> dict: ...
    def delete(self, path: str) -> None: ...


@dataclass
class StoredFile:
    path: str
    url: str


class LocalStorageService:
    """Local/dev storage. NOT for Render ephemeral production persistence.
    Use object-storage implementation in production (S3/R2/Supabase etc.) via env config.
    """

    def __init__(self, base_dir: str = "storage/uploads", base_url: str = "http://localhost:8000"):
        self.base_dir = Path(base_dir)
        self.base_url = base_url.rstrip("/")

    def save(self, file: UploadFile, folder: str = "uploads") -> dict:
        ext = Path(file.filename or "").suffix.lower()
        name = f"{uuid.uuid4().hex}{ext}"
        dest_dir = self.base_dir / folder
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / name
        content = file.file.read()
        dest.write_bytes(content)
        rel = f"{folder}/{name}".replace("\\", "/")
        return {"path": rel, "url": f"{self.base_url}/storage/{rel}"}

    def delete(self, path: str) -> None:
        if not path:
            return
        clean = path.lstrip("/").replace("\\", "/")
        if clean.startswith("storage/"):
            clean = clean[len("storage/"):]
        p = self.base_dir / clean
        if p.exists() and p.is_file():
            p.unlink()


class MockStorageService:
    """For tests/no-external-credentials environments."""

    def __init__(self):
        self.saved: list[dict] = []

    def save(self, file: UploadFile, folder: str = "uploads") -> dict:
        ext = Path(file.filename or "").suffix.lower()
        name = f"{uuid.uuid4().hex}{ext}"
        rel = f"{folder}/{name}"
        data = {"path": rel, "url": f"http://testserver/storage/{rel}", "filename": file.filename}
        self.saved.append(data)
        return {"path": rel, "url": data["url"]}

    def delete(self, path: str) -> None:
        return None


def get_storage_service(settings: Settings | None = None) -> StorageService:
    s = settings or get_settings()
    provider = s.storage_provider

    if provider == "mock":
        return MockStorageService()

    if provider in {"s3", "r2", "supabase", "s3-compatible"}:
        from app.services.s3_storage import S3CompatibleStorageService

        # Settings already enforces required values for staging/production.
        # Keep a safe runtime guard for local/dev misconfiguration.
        missing = []
        if not s.s3_access_key_id:
            missing.append("S3_ACCESS_KEY_ID")
        if not s.s3_secret_access_key:
            missing.append("S3_SECRET_ACCESS_KEY")
        if not s.s3_bucket:
            missing.append("S3_BUCKET")
        if provider == "r2" and not s.s3_endpoint_url:
            missing.append("S3_ENDPOINT_URL")
        if missing:
            raise ValueError(
                f"Konfigurasi storage {provider} belum lengkap. "
                f"Set env: {', '.join(missing)}."
            )
        return S3CompatibleStorageService(
            endpoint_url=s.s3_endpoint_url,
            access_key=s.s3_access_key_id or "",
            secret_key=s.s3_secret_access_key or "",
            bucket=s.s3_bucket or "",
            region=s.s3_region or "auto",
            public_base_url=s.s3_public_base_url,
        )

    if s.is_production_like and provider == "local":
        raise ValueError(
            f"STORAGE_PROVIDER=local tidak diizinkan untuk APP_ENV={s.app_env.upper()} karena filesystem Render tidak persisten. "
            "Gunakan provider object-storage (s3/r2/supabase)."
        )

    return LocalStorageService(base_dir=s.storage_local_dir, base_url=s.app_url)

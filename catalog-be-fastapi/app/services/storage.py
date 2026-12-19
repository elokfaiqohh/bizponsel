import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from fastapi import UploadFile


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


def get_storage_service() -> StorageService:
    provider = os.getenv("STORAGE_PROVIDER", "local").lower()
    base_url = os.getenv("APP_URL", "http://localhost:8000")
    base_dir = os.getenv("STORAGE_LOCAL_DIR", "storage/uploads")
    app_env = (os.getenv("APP_ENV", "local") or "local").strip().lower()
    production_like = app_env in {"staging", "production"}

    if provider == "mock":
        return MockStorageService()
    if provider in {"s3", "r2", "supabase", "s3-compatible"}:
        from app.services.s3_storage import S3CompatibleStorageService
        endpoint = os.getenv("S3_ENDPOINT_URL")
        access_key = os.getenv("S3_ACCESS_KEY_ID")
        secret_key = os.getenv("S3_SECRET_ACCESS_KEY")
        bucket = os.getenv("S3_BUCKET")
        region = os.getenv("S3_REGION", "auto")
        public_base = os.getenv("S3_PUBLIC_BASE_URL")
        missing = [name for name, val in {
            "S3_ACCESS_KEY_ID": access_key,
            "S3_SECRET_ACCESS_KEY": secret_key,
            "S3_BUCKET": bucket,
        }.items() if not val]
        if provider == "r2" and not endpoint:
            missing.append("S3_ENDPOINT_URL")
        if missing:
            raise ValueError(
                f"Konfigurasi storage {provider} belum lengkap. "
                f"Set env: {', '.join(missing)}."
            )
        return S3CompatibleStorageService(endpoint_url=endpoint, access_key=access_key, secret_key=secret_key, bucket=bucket, region=region, public_base_url=public_base)
    if production_like and provider == "local":
        raise ValueError(
            f"STORAGE_PROVIDER=local tidak diizinkan untuk APP_ENV={app_env.upper()} karena filesystem Render tidak persisten. "
            "Gunakan provider object-storage (s3/r2/supabase)."
        )
    return LocalStorageService(base_dir=base_dir, base_url=base_url)

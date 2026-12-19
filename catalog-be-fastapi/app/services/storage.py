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
    # Phase 2B: default local/mockable. Production provider selected by env in future.
    provider = os.getenv("STORAGE_PROVIDER", "local").lower()
    base_url = os.getenv("APP_URL", "http://localhost:8000")
    base_dir = os.getenv("STORAGE_LOCAL_DIR", "storage/uploads")
    if provider == "mock":
        return MockStorageService()
    # "s3"/"r2"/"supabase" placeholders: fall back to local until credentials/config are provided.
    return LocalStorageService(base_dir=base_dir, base_url=base_url)

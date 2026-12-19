import mimetypes
import uuid
from pathlib import Path

from fastapi import UploadFile


class S3CompatibleStorageService:
    """S3-compatible object storage (AWS S3 / Cloudflare R2 / MinIO / Supabase S3 gateway).

    Requires env vars:
      S3_ENDPOINT_URL (optional for AWS)
      S3_ACCESS_KEY_ID
      S3_SECRET_ACCESS_KEY
      S3_BUCKET
      S3_REGION (default: auto/us-east-1)
      S3_PUBLIC_BASE_URL (optional; used to build public URL)
    """

    def __init__(self, *, endpoint_url: str | None, access_key: str, secret_key: str, bucket: str, region: str = "auto", public_base_url: str | None = None):
        try:
            import boto3  # type: ignore
        except Exception as e:
            raise RuntimeError("boto3 is required for S3-compatible storage provider") from e
        self.bucket = bucket
        self.public_base_url = public_base_url.rstrip("/") if public_base_url else None
        self.endpoint_url = endpoint_url
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
        )

    def save(self, file: UploadFile, folder: str = "uploads") -> dict:
        ext = Path(file.filename or "").suffix.lower()
        key = f"{folder}/{uuid.uuid4().hex}{ext}".replace("\\", "/")
        content = file.file.read()
        content_type = file.content_type or mimetypes.guess_type(file.filename or "")[0] or "application/octet-stream"
        self.client.put_object(Bucket=self.bucket, Key=key, Body=content, ContentType=content_type)
        if self.public_base_url:
            url = f"{self.public_base_url}/{key}"
        elif self.endpoint_url:
            url = f"{self.endpoint_url.rstrip('/')}/{self.bucket}/{key}"
        else:
            url = f"https://{self.bucket}.s3.amazonaws.com/{key}"
        return {"path": key, "url": url}

    def delete(self, path: str) -> None:
        if not path:
            return
        key = self._path_to_key(path)
        if not key:
            return
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def _path_to_key(self, path: str) -> str:
        raw = (path or "").strip()
        if not raw:
            return ""
        # Accept stored key, /storage/key, full public URL, or endpoint-style URL.
        if raw.startswith(("http://", "https://")):
            from urllib.parse import urlparse

            parsed = urlparse(raw)
            key = parsed.path.lstrip("/")
            if self.public_base_url:
                public_path = urlparse(self.public_base_url).path.strip("/")
                if public_path and (key == public_path or key.startswith(public_path + "/")):
                    return key[len(public_path) + 1:]
            bucket_prefix = f"{self.bucket}/"
            if key.startswith(bucket_prefix):
                return key[len(bucket_prefix):]
            return key
        key = raw.lstrip("/").replace("\\", "/")
        if key.startswith("storage/"):
            key = key[len("storage/"):]
        return key

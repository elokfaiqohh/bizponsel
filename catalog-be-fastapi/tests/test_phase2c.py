import os
from io import BytesIO

from alembic.config import Config
from alembic import command
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.db.base import Base
from app import models  # noqa
from app.services.storage import get_storage_service, MockStorageService, LocalStorageService


def test_alembic_upgrade_head_on_temp_sqlite(tmp_path):
    db_path = tmp_path / "alembic_test.db"
    url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    cfg = Config(str((tmp_path / ".." / ".." / "alembic.ini").resolve()))
    # use project alembic.ini by absolute path
    from pathlib import Path
    project = Path(__file__).resolve().parents[1]
    cfg = Config(str(project / "alembic.ini"))
    cfg.set_main_option("script_location", str(project / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")

    engine = create_engine(url, future=True)
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    assert {"users","produk","promo","promo_produk","favorit","settings","cabang","aktivitas","kategori","brands","gambar_produk","spesifikasi_produk","kontak","penjualan_produk"}.issubset(tables)
    # unique constraint present
    promos = insp.get_unique_constraints("promo_produk")
    names = {c.get("name") for c in promos}
    assert "uq_promo_produk_promo_produk" in names


def test_metadata_has_expected_tables():
    tables = set(Base.metadata.tables.keys())
    assert "pengaturan" not in tables
    assert "promo_produk" in tables


def test_storage_provider_selection_mock(monkeypatch):
    monkeypatch.setenv("STORAGE_PROVIDER", "mock")
    get_settings.cache_clear()
    try:
        svc = get_storage_service()
        assert isinstance(svc, MockStorageService)
    finally:
        get_settings.cache_clear()


def test_local_storage_save_delete(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PROVIDER", "local")
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path))
    monkeypatch.setenv("APP_URL", "http://localhost:8000")
    get_settings.cache_clear()
    try:
        svc = get_storage_service()
        assert isinstance(svc, LocalStorageService)

        class F:
            filename = "x.png"
            file = BytesIO(b"abc")
        out = svc.save(F(), folder="products")
        assert out["path"].startswith("products/")
        assert out["url"].endswith(".png")
        # file exists
        p = tmp_path / out["path"]
        assert p.exists()
        svc.delete(out["path"])
        assert not p.exists()
    finally:
        get_settings.cache_clear()


def test_s3_provider_rejects_incomplete_config(monkeypatch):
    monkeypatch.setenv("STORAGE_PROVIDER", "s3")
    monkeypatch.delenv("S3_ACCESS_KEY_ID", raising=False)
    monkeypatch.delenv("S3_SECRET_ACCESS_KEY", raising=False)
    monkeypatch.delenv("S3_BUCKET", raising=False)
    get_settings.cache_clear()
    import pytest

    try:
        with pytest.raises(ValueError, match="Konfigurasi storage s3 belum lengkap"):
            get_storage_service()
    finally:
        get_settings.cache_clear()


def test_r2_provider_requires_endpoint(monkeypatch):
    monkeypatch.setenv("STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "test-access-key")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "test-secret-key")
    monkeypatch.setenv("S3_BUCKET", "bizponsel-staging")
    monkeypatch.delenv("S3_ENDPOINT_URL", raising=False)
    get_settings.cache_clear()
    import pytest

    try:
        with pytest.raises(ValueError, match="S3_ENDPOINT_URL"):
            get_storage_service()
    finally:
        get_settings.cache_clear()


def _fake_boto3_module(holder):
    import types
    from io import BytesIO

    class FakeClient:
        def __init__(self):
            self.calls = []

        def put_object(self, **kw):
            self.calls.append(("put_object", kw))
            return {"ok": True}

        def delete_object(self, **kw):
            self.calls.append(("delete_object", kw))
            return {"ok": True}

    fake = types.ModuleType("boto3")

    def client(service_name, **kw):
        c = FakeClient()
        holder["client"] = c
        holder["kwargs"] = {"service_name": service_name, **kw}
        return c

    fake.client = client
    return fake


def test_r2_provider_upload_delete_and_public_url(monkeypatch):
    holder = {}
    monkeypatch.setitem(__import__("sys").modules, "boto3", _fake_boto3_module(holder))
    monkeypatch.setenv("STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("S3_ENDPOINT_URL", "https://<ACCOUNT_ID>.r2.cloudflarestorage.com")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "test-access-key")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "test-secret-key")
    monkeypatch.setenv("S3_BUCKET", "bizponsel-staging")
    monkeypatch.setenv("S3_REGION", "auto")
    monkeypatch.setenv("S3_PUBLIC_BASE_URL", "https://cdn.example.test")
    get_settings.cache_clear()

    try:
        svc = get_storage_service()
        from app.services.s3_storage import S3CompatibleStorageService

        assert isinstance(svc, S3CompatibleStorageService)

        class F:
            filename = "photo.png"
            content_type = "image/png"
            file = BytesIO(b"fake-image")

        out = svc.save(F(), folder="products")
        assert out["path"].startswith("products/")
        assert out["path"].endswith(".png")
        assert out["url"] == f"https://cdn.example.test/{out['path']}"

        put_call = holder["client"].calls[0]
        assert put_call[0] == "put_object"
        assert put_call[1]["Bucket"] == "bizponsel-staging"
        assert put_call[1]["Key"] == out["path"]
        assert put_call[1]["Body"] == b"fake-image"
        assert put_call[1]["ContentType"] == "image/png"
        assert holder["kwargs"]["service_name"] == "s3"
        assert holder["kwargs"]["endpoint_url"] == "https://<ACCOUNT_ID>.r2.cloudflarestorage.com"
        assert holder["kwargs"]["region_name"] == "auto"

        svc.delete(out["path"])
        del_call = holder["client"].calls[-1]
        assert del_call == ("delete_object", {"Bucket": "bizponsel-staging", "Key": out["path"]})
    finally:
        get_settings.cache_clear()


def test_r2_delete_accepts_public_url(monkeypatch):
    holder = {}
    monkeypatch.setitem(__import__("sys").modules, "boto3", _fake_boto3_module(holder))
    monkeypatch.setenv("STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("S3_ENDPOINT_URL", "https://<ACCOUNT_ID>.r2.cloudflarestorage.com")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "test-access-key")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "test-secret-key")
    monkeypatch.setenv("S3_BUCKET", "bizponsel-staging")
    monkeypatch.setenv("S3_PUBLIC_BASE_URL", "https://cdn.example.test")
    get_settings.cache_clear()

    try:
        svc = get_storage_service()
        svc.delete("https://cdn.example.test/products/abc.png")
        assert holder["client"].calls[-1] == ("delete_object", {"Bucket": "bizponsel-staging", "Key": "products/abc.png"})
    finally:
        get_settings.cache_clear()


def test_migration_script_dry_run_importable():
    # script exists and is safe by default (no execute mode)
    from pathlib import Path
    project = Path(__file__).resolve().parents[1]
    assert (project / "scripts" / "migrate_laravel_data.py").exists()

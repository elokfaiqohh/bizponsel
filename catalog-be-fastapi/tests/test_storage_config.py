import pytest

from app.core.config import Settings, get_settings
from app.services.storage import LocalStorageService, MockStorageService, get_storage_service


def _base(**overrides):
    data = dict(
        APP_ENV="local",
        APP_DEBUG=False,
        APP_URL="http://localhost:8000",
        DATABASE_URL="sqlite+pysqlite:///:memory:",
        SECRET_KEY="test-secret-key-12345678901234567890",
        CORS_ALLOWED_ORIGINS="http://localhost:5173",
        STORAGE_PROVIDER="local",
        STORAGE_LOCAL_DIR="storage/uploads",
        S3_ENDPOINT_URL=None,
        S3_ACCESS_KEY_ID=None,
        S3_SECRET_ACCESS_KEY=None,
        S3_BUCKET=None,
        S3_REGION="auto",
        S3_PUBLIC_BASE_URL=None,
    )
    data.update(overrides)
    return data


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_storage_provider_rejects_invalid_value():
    with pytest.raises(ValueError, match="STORAGE_PROVIDER tidak valid"):
        Settings(**_base(STORAGE_PROVIDER="ftp"))


def test_staging_r2_requires_public_base_url_fail_closed():
    with pytest.raises(ValueError, match="S3_PUBLIC_BASE_URL"):
        Settings(**_base(
            APP_ENV="staging",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="a-very-long-random-secret-key-123456",
            CORS_ALLOWED_ORIGINS="https://fe.example.com",
            STORAGE_PROVIDER="r2",
            S3_ENDPOINT_URL="https://account-id.r2.cloudflarestorage.com",
            S3_ACCESS_KEY_ID="dummy-access",
            S3_SECRET_ACCESS_KEY="dummy-secret",
            S3_BUCKET="bizponsel-assets",
            S3_PUBLIC_BASE_URL=None,
        ))


def test_staging_r2_requires_endpoint_bucket_and_keys_fail_closed():
    with pytest.raises(ValueError) as exc:
        Settings(**_base(
            APP_ENV="staging",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="a-very-long-random-secret-key-123456",
            CORS_ALLOWED_ORIGINS="https://fe.example.com",
            STORAGE_PROVIDER="r2",
            S3_ENDPOINT_URL=None,
            S3_ACCESS_KEY_ID=None,
            S3_SECRET_ACCESS_KEY=None,
            S3_BUCKET=None,
            S3_PUBLIC_BASE_URL="https://cdn.example.com",
        ))
    msg = str(exc.value)
    assert "S3_ENDPOINT_URL" in msg
    assert "S3_ACCESS_KEY_ID" in msg
    assert "S3_SECRET_ACCESS_KEY" in msg
    assert "S3_BUCKET" in msg
    assert "dummy-secret" not in msg


def test_staging_r2_accepts_complete_dummy_config():
    s = Settings(**_base(
        APP_ENV="staging",
        DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
        SECRET_KEY="a-very-long-random-secret-key-123456",
        CORS_ALLOWED_ORIGINS="https://fe.example.com",
        STORAGE_PROVIDER="r2",
        S3_ENDPOINT_URL="https://account-id.r2.cloudflarestorage.com",
        S3_ACCESS_KEY_ID="dummy-access",
        S3_SECRET_ACCESS_KEY="dummy-secret",
        S3_BUCKET="bizponsel-assets",
        S3_REGION="auto",
        S3_PUBLIC_BASE_URL="https://cdn.example.com/",
    ))
    assert s.storage_provider == "r2"
    assert s.s3_public_base_url == "https://cdn.example.com"


def test_get_storage_service_uses_settings_local_and_mock():
    local = get_storage_service(Settings(**_base(STORAGE_PROVIDER="local")))
    mock = get_storage_service(Settings(**_base(STORAGE_PROVIDER="mock")))
    assert isinstance(local, LocalStorageService)
    assert isinstance(mock, MockStorageService)

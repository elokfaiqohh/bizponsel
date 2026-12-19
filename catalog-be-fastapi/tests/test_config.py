from pathlib import Path

import pytest
from alembic.config import Config

from app.core.config import Settings, get_settings


def _base_kwargs(**overrides):
    data = {
        "APP_ENV": "local",
        "DATABASE_URL": "sqlite+pysqlite:///:memory:",
        "SECRET_KEY": "test-secret-key",
        "CORS_ALLOWED_ORIGINS": "http://localhost:5173",
    }
    data.update(overrides)
    return data


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_cors_origins_parsing():
    s = Settings(**_base_kwargs(CORS_ALLOWED_ORIGINS="http://a.com, http://b.com ,"))
    assert s.cors_origins_list == ["http://a.com", "http://b.com"]


def test_cors_origins_trailing_slash_normalized():
    s = Settings(**_base_kwargs(CORS_ALLOWED_ORIGINS="https://bizponsel.pages.dev/, https://admin.example.com/ "))
    assert s.cors_origins_list == ["https://bizponsel.pages.dev", "https://admin.example.com"]


def test_default_app_name():
    s = Settings(**_base_kwargs())
    assert "Catalog" in s.app_name


def test_local_env_allows_dev_defaults(monkeypatch):
    for key in ["APP_ENV", "DATABASE_URL", "SECRET_KEY", "CORS_ALLOWED_ORIGINS"]:
        monkeypatch.delenv(key, raising=False)
    s = Settings(_env_file=None)
    assert s.app_env == "local"
    assert s.database_url.startswith("postgresql+psycopg://")


def test_app_env_rejects_invalid_value():
    with pytest.raises(ValueError):
        Settings(**_base_kwargs(APP_ENV="prod"))


def test_staging_requires_database_url():
    with pytest.raises(ValueError, match="DATABASE_URL wajib disetel"):
        Settings(**_base_kwargs(APP_ENV="staging", DATABASE_URL=""))


def test_production_requires_database_url():
    with pytest.raises(ValueError, match="DATABASE_URL wajib disetel"):
        Settings(**_base_kwargs(APP_ENV="production", DATABASE_URL=""))


def test_staging_rejects_local_default_database_url():
    with pytest.raises(ValueError, match="default lokal"):
        Settings(
            APP_ENV="staging",
            DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/catalog_bisponsel",
            SECRET_KEY="a-very-long-random-secret-key-123456",
            CORS_ALLOWED_ORIGINS="https://staging.example.com",
        )


def test_staging_requires_secret_key():
    with pytest.raises(ValueError, match="SECRET_KEY wajib disetel"):
        Settings(
            APP_ENV="staging",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="",
            CORS_ALLOWED_ORIGINS="https://staging.example.com",
        )


def test_production_requires_secret_key():
    with pytest.raises(ValueError, match="SECRET_KEY wajib disetel"):
        Settings(
            APP_ENV="production",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="",
            CORS_ALLOWED_ORIGINS="https://app.example.com",
        )


def test_placeholder_secret_rejected_in_staging():
    with pytest.raises(ValueError, match="placeholder"):
        Settings(
            APP_ENV="staging",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="change-this-to-a-long-random-secret",
            CORS_ALLOWED_ORIGINS="https://staging.example.com",
        )


def test_placeholder_secret_rejected_in_production():
    with pytest.raises(ValueError, match="placeholder"):
        Settings(
            APP_ENV="production",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="change-this-to-a-long-random-secret",
            CORS_ALLOWED_ORIGINS="https://app.example.com",
        )


def test_short_secret_rejected_in_staging():
    with pytest.raises(ValueError, match="minimal 32 karakter"):
        Settings(
            APP_ENV="staging",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="short-secret",
            CORS_ALLOWED_ORIGINS="https://staging.example.com",
        )


def test_staging_accepts_valid_neon_url_and_secret():
    s = Settings(
        APP_ENV="staging",
        DATABASE_URL="postgresql+psycopg://user:pass@ep-neon.example/dbname?sslmode=require",
        SECRET_KEY="a-very-long-random-secret-key-123456",
        CORS_ALLOWED_ORIGINS="https://staging-fe.example.com",
    )
    assert s.app_env == "staging"
    assert s.database_url.startswith("postgresql+psycopg://")
    assert "sslmode=require" in s.database_url


def test_staging_cors_rejects_wildcard():
    with pytest.raises(ValueError, match="wildcard"):
        Settings(
            APP_ENV="staging",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="a-very-long-random-secret-key-123456",
            CORS_ALLOWED_ORIGINS="*",
        )


def test_staging_requires_explicit_cors_origin():
    with pytest.raises(ValueError, match="CORS_ALLOWED_ORIGINS wajib disetel"):
        Settings(
            APP_ENV="staging",
            DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
            SECRET_KEY="a-very-long-random-secret-key-123456",
            CORS_ALLOWED_ORIGINS="",
        )


def test_staging_accepts_explicit_cors_origins():
    s = Settings(
        APP_ENV="staging",
        DATABASE_URL="postgresql+psycopg://user:pass@ep-neon/db?sslmode=require",
        SECRET_KEY="a-very-long-random-secret-key-123456",
        CORS_ALLOWED_ORIGINS="https://fe.example.com,https://admin.example.com",
    )
    assert s.cors_origins_list == ["https://fe.example.com", "https://admin.example.com"]

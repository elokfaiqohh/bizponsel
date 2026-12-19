from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ALLOWED_APP_ENVS = {"local", "staging", "production"}
ALLOWED_STORAGE_PROVIDERS = {"local", "mock", "s3", "r2", "supabase", "s3-compatible"}
OBJECT_STORAGE_PROVIDERS = {"s3", "r2", "supabase", "s3-compatible"}
PLACEHOLDER_SECRET = "change-this-to-a-long-random-secret"
LOCAL_DEFAULT_DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/catalog_bisponsel"
LOCAL_DEFAULT_CORS = "http://localhost:5173,http://127.0.0.1:5173"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Catalog BizPonsel API"
    app_env: str = "local"
    app_debug: bool = False
    app_url: str = "http://localhost:8000"

    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = Field(default="", alias="DATABASE_URL")

    secret_key: str = Field(default="", alias="SECRET_KEY")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080  # 7 days, reasonable default

    cors_allowed_origins: str = Field(default="", alias="CORS_ALLOWED_ORIGINS")

    storage_provider: str = Field(default="local", alias="STORAGE_PROVIDER")
    storage_local_dir: str = Field(default="storage/uploads", alias="STORAGE_LOCAL_DIR")
    s3_endpoint_url: str | None = Field(default=None, alias="S3_ENDPOINT_URL")
    s3_access_key_id: str | None = Field(default=None, alias="S3_ACCESS_KEY_ID")
    s3_secret_access_key: str | None = Field(default=None, alias="S3_SECRET_ACCESS_KEY")
    s3_bucket: str | None = Field(default=None, alias="S3_BUCKET")
    s3_region: str = Field(default="auto", alias="S3_REGION")
    s3_public_base_url: str | None = Field(default=None, alias="S3_PUBLIC_BASE_URL")

    @field_validator("app_env")
    @classmethod
    def validate_app_env(cls, v: str) -> str:
        normalized = (v or "").strip().lower()
        if normalized not in ALLOWED_APP_ENVS:
            allowed = ", ".join(sorted(ALLOWED_APP_ENVS))
            raise ValueError(f"APP_ENV tidak valid. Gunakan salah satu: {allowed}.")
        return normalized

    @field_validator("cors_allowed_origins")
    @classmethod
    def strip_origins(cls, v: str) -> str:
        cleaned = []
        for origin in v.split(","):
            o = origin.strip().rstrip("/")
            if o:
                cleaned.append(o)
        return ",".join(cleaned)

    @field_validator("storage_provider")
    @classmethod
    def validate_storage_provider(cls, v: str) -> str:
        normalized = (v or "local").strip().lower()
        if normalized not in ALLOWED_STORAGE_PROVIDERS:
            allowed = ", ".join(sorted(ALLOWED_STORAGE_PROVIDERS))
            raise ValueError(f"STORAGE_PROVIDER tidak valid. Gunakan salah satu: {allowed}.")
        return normalized

    @field_validator("s3_endpoint_url", "s3_public_base_url")
    @classmethod
    def normalize_url_setting(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip().rstrip("/")
        return cleaned or None

    @field_validator("s3_access_key_id", "s3_secret_access_key", "s3_bucket", "s3_region")
    @classmethod
    def normalize_text_setting(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = str(v).strip()
        return cleaned or None

    @property
    def cors_origins_list(self) -> list[str]:
        if not self.cors_allowed_origins:
            return []
        return [o.strip().rstrip("/") for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def is_production_like(self) -> bool:
        return self.app_env in {"staging", "production"}

    @property
    def is_object_storage(self) -> bool:
        return self.storage_provider in OBJECT_STORAGE_PROVIDERS

    @property
    def object_storage_public_base_url(self) -> str | None:
        return self.s3_public_base_url

    @model_validator(mode="after")
    def validate_runtime_security(self) -> "Settings":
        if not self.is_production_like:
            # Local development defaults only.
            if not self.database_url:
                self.database_url = LOCAL_DEFAULT_DATABASE_URL
            if not self.secret_key:
                self.secret_key = PLACEHOLDER_SECRET
            if not self.cors_allowed_origins:
                self.cors_allowed_origins = LOCAL_DEFAULT_CORS
            if self.storage_provider == "local" and not self.storage_local_dir:
                self.storage_local_dir = "storage/uploads"
            return self

        env_name = self.app_env.upper()
        if not self.database_url or self.database_url == LOCAL_DEFAULT_DATABASE_URL:
            raise ValueError(f"DATABASE_URL wajib disetel untuk APP_ENV={env_name} dan tidak boleh memakai default lokal.")

        if not self.secret_key:
            raise ValueError(f"SECRET_KEY wajib disetel untuk APP_ENV={env_name}.")
        if self.secret_key == PLACEHOLDER_SECRET:
            raise ValueError(f"SECRET_KEY tidak boleh memakai nilai placeholder untuk APP_ENV={env_name}.")
        if len(self.secret_key) < 32:
            raise ValueError(f"SECRET_KEY minimal 32 karakter untuk APP_ENV={env_name}.")

        origins = self.cors_origins_list
        if not origins:
            raise ValueError(f"CORS_ALLOWED_ORIGINS wajib disetel untuk APP_ENV={env_name}.")
        if any(o == "*" for o in origins):
            raise ValueError(f"CORS_ALLOWED_ORIGINS tidak boleh memakai wildcard '*' saat APP_ENV={env_name}.")

        if self.storage_provider == "local":
            raise ValueError(
                f"STORAGE_PROVIDER=local tidak diizinkan untuk APP_ENV={env_name} karena filesystem Render tidak persisten. "
                "Gunakan provider object-storage (s3/r2/supabase)."
            )

        if self.storage_provider in OBJECT_STORAGE_PROVIDERS:
            missing = []
            if not self.s3_access_key_id:
                missing.append("S3_ACCESS_KEY_ID")
            if not self.s3_secret_access_key:
                missing.append("S3_SECRET_ACCESS_KEY")
            if not self.s3_bucket:
                missing.append("S3_BUCKET")
            if self.storage_provider == "r2" and not self.s3_endpoint_url:
                missing.append("S3_ENDPOINT_URL")
            if not self.s3_public_base_url:
                missing.append("S3_PUBLIC_BASE_URL")
            if missing:
                raise ValueError(
                    f"Konfigurasi storage {self.storage_provider} belum lengkap untuk APP_ENV={env_name}. "
                    f"Set env: {', '.join(missing)}."
                )

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

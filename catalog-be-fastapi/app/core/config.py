from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ALLOWED_APP_ENVS = {"local", "staging", "production"}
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

    @property
    def cors_origins_list(self) -> list[str]:
        if not self.cors_allowed_origins:
            return []
        return [o.strip().rstrip("/") for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def is_production_like(self) -> bool:
        return self.app_env in {"staging", "production"}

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

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

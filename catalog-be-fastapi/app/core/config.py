from functools import lru_cache
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Catalog BizPonsel API"
    app_env: str = "local"
    app_debug: bool = False
    app_url: str = "http://localhost:8000"

    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/catalog_bisponsel",
        alias="DATABASE_URL",
    )

    secret_key: str = Field(default="change-this-to-a-long-random-secret", alias="SECRET_KEY")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080  # 7 days, reasonable default

    cors_allowed_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ALLOWED_ORIGINS",
    )

    @field_validator("cors_allowed_origins")
    @classmethod
    def strip_origins(cls, v: str) -> str:
        return ",".join([o.strip() for o in v.split(",") if o.strip()])

    @property
    def cors_origins_list(self) -> list[str]:
        if not self.cors_allowed_origins:
            return []
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

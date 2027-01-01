from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "DocuMind"
    app_env: str = "development"

    database_url: str = "postgresql+psycopg://documind:documind@localhost:5432/documind"
    jwt_secret_key: str = Field(..., min_length=16)
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = Field(default=60, ge=5, le=1440)

    storage_backend: str = "local"
    storage_local_dir: Path = Path("./data/uploads")

    max_file_size_mb: int = Field(default=20, ge=1, le=200)
    max_files_per_upload: int = Field(default=5, ge=1, le=20)
    max_docx_uncompressed_mb: int = Field(default=100, ge=10, le=500)
    max_docx_entries: int = Field(default=5000, ge=100, le=20000)

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def max_docx_uncompressed_bytes(self) -> int:
        return self.max_docx_uncompressed_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
import re
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    APP_NAME: str = "Matches Analytics API"
    APP_VERSION: str = "0.1.0"
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    OWNER_TOKEN: SecretStr = SecretStr("")
    PUBLIC_WORKSPACE_ID: int = Field(default=1, gt=0)
    LOGO_DIR: Path = Path("uploads/logos")
    LOGO_STORAGE: Literal["local", "s3"] = "local"
    LOGO_BUCKET: str = "escudos"

    DB_HOST: str = "db"
    DB_PORT: int = 5432
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    DB_SSLMODE: Literal["require", "verify-ca", "verify-full"] | None = None

    model_config = SettingsConfigDict(
        hide_input_in_errors=True,
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("OWNER_TOKEN")
    @classmethod
    def validate_owner_token(cls, value: SecretStr) -> SecretStr:
        token = value.get_secret_value()
        if token and not re.fullmatch(r"[A-Za-z0-9_-]{32,}", token):
            raise ValueError("Usa una clave aleatoria URL-safe de al menos 32 caracteres.")
        return value

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.DB_USER,
            password=self.DB_PASSWORD,
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
            query={"sslmode": self.DB_SSLMODE} if self.DB_SSLMODE else {},
        )


settings = Settings()

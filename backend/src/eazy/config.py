"""Local-only configuration: no credential discovery or cloud fallback."""

from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="forbid", populate_by_name=True)

    environment: Literal["development", "test"] = Field("development", alias="EAZY_ENV")
    api_prefix: Literal["/api/v1"] = Field("/api/v1", alias="EAZY_API_PREFIX")
    timezone: Literal["Asia/Kuala_Lumpur"] = Field("Asia/Kuala_Lumpur", alias="EAZY_TIMEZONE")
    use_emulators: bool = Field(True, alias="EAZY_USE_EMULATORS")
    project_id: str = Field(
        "demo-eazy-local", alias="FIREBASE_PROJECT_ID", pattern=r"^demo-[a-z0-9-]+$"
    )
    auth_host: str = Field("127.0.0.1:9099", alias="FIREBASE_AUTH_EMULATOR_HOST")
    firestore_host: str = Field("127.0.0.1:8081", alias="FIRESTORE_EMULATOR_HOST")
    database_host: str = Field("127.0.0.1:9000", alias="FIREBASE_DATABASE_EMULATOR_HOST")
    financial_simulation: bool = Field(False, alias="EAZY_FINANCIAL_SIMULATION")
    device_ingestion: bool = Field(False, alias="EAZY_DEVICE_INGESTION")
    device_operator_uids: str = Field("", alias="EAZY_DEVICE_OPERATOR_UIDS")
    test_verifier_uids: str = Field("", alias="EAZY_TEST_VERIFIER_UIDS")
    max_financial_sen: int = Field(100_000, ge=1, le=100_000_000, alias="EAZY_MAX_FINANCIAL_SEN")
    recent_auth_seconds: int = Field(300, ge=1, le=300, alias="EAZY_RECENT_AUTH_SECONDS")
    web_origins: str = Field("http://localhost:8080", alias="EAZY_WEB_ORIGINS")

    @field_validator("auth_host", "firestore_host", "database_host")
    @classmethod
    def local_host_port(cls, value: str) -> str:
        parsed = urlsplit("//" + value)
        if (
            parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
            or parsed.username
            or parsed.password
            or parsed.path
            or parsed.query
            or parsed.fragment
            or parsed.port is None
            or not 1 <= parsed.port <= 65535
        ):
            raise ValueError("Emulator address must be a loopback host:port")
        return value

    @field_validator("web_origins")
    @classmethod
    def local_origins(cls, value: str) -> str:
        for origin in value.split(","):
            parsed = urlsplit(origin.strip())
            if (
                parsed.scheme != "http"
                or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
                or parsed.username
                or parsed.password
                or parsed.path
                or parsed.query
                or parsed.fragment
                or parsed.port is None
            ):
                raise ValueError("Only explicit local HTTP origins are supported in Stage 1")
        return value

    @model_validator(mode="after")
    def emulator_only(self) -> Self:
        if not self.use_emulators:
            raise ValueError("Stage 1 supports emulators only")
        return self

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.web_origins.split(",")]


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError:
        # Pydantic error representations can contain supplied values, including extras.
        raise RuntimeError("Invalid local settings. Use the emulator-only .env.example.") from None

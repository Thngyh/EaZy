"""Explicit Local/Staging profiles; validate before creating any SDK clients."""

import os
import re
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]
DNS_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
SPARK_STAGING_PROJECT = "eazy-staging-4aca4"


def private_local_host(value: str) -> bool:
    if value == "localhost":
        return True
    try:
        address = IPv4Address(value)
    except ValueError:
        return False
    return address.is_loopback or any(
        address in IPv4Network(network)
        for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    )


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="forbid", populate_by_name=True)

    environment: Literal["development", "test", "staging"] = Field("development", alias="EAZY_ENV")
    api_prefix: Literal["/api/v1"] = Field("/api/v1", alias="EAZY_API_PREFIX")
    timezone: Literal["Asia/Kuala_Lumpur"] = Field("Asia/Kuala_Lumpur", alias="EAZY_TIMEZONE")
    use_emulators: bool = Field(True, alias="EAZY_USE_EMULATORS")
    project_id: str = Field("demo-eazy-local", alias="FIREBASE_PROJECT_ID")
    auth_host: str | None = Field(None, alias="FIREBASE_AUTH_EMULATOR_HOST")
    firestore_host: str | None = Field(None, alias="FIRESTORE_EMULATOR_HOST")
    database_host: str | None = Field(None, alias="FIREBASE_DATABASE_EMULATOR_HOST")
    staging_project_id: str | None = Field(None, alias="EAZY_STAGING_PROJECT_ID")
    database_url: str | None = Field(None, alias="EAZY_RTDB_URL")
    database_project_id: str | None = Field(None, alias="EAZY_RTDB_PROJECT_ID")
    runtime_service_account: str | None = Field(None, alias="EAZY_RUNTIME_SERVICE_ACCOUNT")
    spark_local: bool = Field(False, alias="EAZY_SPARK_LOCAL")
    device_telemetry_enabled: bool = Field(False, alias="EAZY_DEVICE_TELEMETRY_ENABLED")
    financial_simulation: bool = Field(False, alias="EAZY_FINANCIAL_SIMULATION")
    control_demo_enabled: bool = Field(False, alias="EAZY_CONTROL_DEMO_ENABLED")
    analysis_enabled: bool = Field(False, alias="EAZY_ANALYSIS_ENABLED")
    test_verifier_uids: str = Field("", alias="EAZY_TEST_VERIFIER_UIDS")
    max_financial_sen: int = Field(100_000, ge=1, le=100_000_000, alias="EAZY_MAX_FINANCIAL_SEN")
    recent_auth_seconds: int = Field(300, ge=1, le=300, alias="EAZY_RECENT_AUTH_SECONDS")
    web_origins: str = Field("http://localhost:8080", alias="EAZY_WEB_ORIGINS")

    @field_validator("auth_host", "firestore_host", "database_host")
    @classmethod
    def local_host_port(cls, value: str | None) -> str | None:
        if value is None:
            return value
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

    @model_validator(mode="after")
    def validated_profile(self) -> Self:
        return self.validate_profile()

    def validate_profile(self) -> Self:
        if self.spark_local and (
            not self.is_staging or self.project_id != SPARK_STAGING_PROJECT or self.use_emulators
        ):
            raise ValueError("Spark local staging requires the dedicated cloud test project")
        if type(self.analysis_enabled) is not bool:
            raise ValueError("Local analysis flag must be a validated boolean")
        if self.analysis_enabled and not self.simulation_profile:
            raise ValueError("Advisory analysis requires the explicit Local demo profile")
        if type(self.control_demo_enabled) is not bool:
            raise ValueError("Synthetic demonstration flag must be a validated boolean")
        if self.control_demo_enabled and not self.simulation_profile:
            raise ValueError(
                "Synthetic control demonstration requires the explicit Local demo profile"
            )
        if self.project_id == "eazy-1d9af":
            raise ValueError("Production is not an allowed target")
        if self.device_telemetry_enabled and self.is_staging:
            raise ValueError("Device ingress is outside C1")
        if self.is_staging:
            # Check raw input before strip/urlsplit can hide controls or Unicode whitespace.
            if any(
                ord(char) < 32 or ord(char) == 127 or (char.isspace() and char != " ")
                for char in self.web_origins
            ):
                raise ValueError("Staging origins cannot contain controls or non-ASCII whitespace")
            self.assert_staging_environment()
            if (
                self.use_emulators
                or not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", self.project_id)
                or self.project_id.startswith("demo-")
                or self.staging_project_id != self.project_id
                or self.database_project_id != self.project_id
                or any((self.auth_host, self.firestore_host, self.database_host))
                or (not self.spark_local and (self.financial_simulation or self.test_verifier_uids))
            ):
                raise ValueError(
                    "Staging requires one explicit non-demo project and no Local features"
                )
            account = self.runtime_service_account or ""
            if not re.fullmatch(
                r"[a-z][a-z0-9-]{4,28}[a-z0-9]@"
                + re.escape(self.project_id)
                + r"\.iam\.gserviceaccount\.com",
                account,
            ):
                raise ValueError("Configure the dedicated runtime service account for this project")
            database = urlsplit(self.database_url or "")
            host = database.hostname or ""
            if (
                database.scheme != "https"
                or not re.fullmatch(
                    DNS_LABEL
                    + r"(?:\.firebaseio\.com|\."
                    + DNS_LABEL
                    + r"\.firebasedatabase\.app)",
                    host,
                )
                or self.database_url != "https://" + host
            ):
                raise ValueError(
                    "Configure the exact HTTPS Firebase database origin without a path"
                )
        else:
            if not self.use_emulators or not re.fullmatch(r"demo-[a-z0-9-]+", self.project_id):
                raise ValueError("Local requires loopback emulators and a demo project")
            if any(
                (
                    self.staging_project_id,
                    self.database_url,
                    self.database_project_id,
                    self.runtime_service_account,
                )
            ):
                raise ValueError("Cloud configuration is not allowed in Local")
            self.auth_host = self.auth_host or "127.0.0.1:9099"
            self.firestore_host = self.firestore_host or "127.0.0.1:8081"
            self.database_host = self.database_host or "127.0.0.1:9000"
        for origin in self.origins:
            parsed = urlsplit(origin.strip())
            if (
                parsed.scheme != ("https" if self.is_staging else "http")
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
                or not parsed.hostname
                or (parsed.port is not None and not 1 <= parsed.port <= 65535)
            ):
                raise ValueError("Use explicit origins without credentials, paths or queries")
            if self.is_staging:
                # urlsplit drops empty query/fragment delimiters and an empty port.
                if "?" in origin or "#" in origin or parsed.netloc.endswith(":"):
                    raise ValueError("Staging origins cannot contain delimiters or an empty port")
                if self.spark_local and private_local_host(parsed.hostname):
                    continue
                if not re.fullmatch(DNS_LABEL + r"(?:\." + DNS_LABEL + r")+", parsed.hostname) or (
                    parsed.hostname in {"localhost", "127.0.0.1"}
                    or parsed.hostname.endswith((".localhost", ".local"))
                    or re.fullmatch(r"[0-9.]+", parsed.hostname)
                ):
                    raise ValueError("Staging requires explicit HTTPS DNS origins")
            elif parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.port is None:
                raise ValueError("Local requires explicit loopback HTTP origins with ports")
        return self

    @property
    def is_staging(self) -> bool:
        return self.environment == "staging"

    @property
    def simulation_profile(self) -> bool:
        return (
            self.spark_local
            and self.is_staging
            and not self.use_emulators
            and self.project_id == SPARK_STAGING_PROJECT
        ) or (
            self.environment in {"development", "test"}
            and self.use_emulators
            and self.project_id == "demo-eazy-local"
        )

    def assert_staging_environment(self) -> None:
        """SDK emulator switches are process-global, including ones Settings does not consume."""
        if not self.is_staging or any(
            name
            in {
                "FIRESTORE_EMULATOR_HOST",
                "DATASTORE_EMULATOR_HOST",
                "GOOGLE_APPLICATION_CREDENTIALS",
                "CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE",
            }
            or (name.startswith("FIREBASE_") and name.endswith("_EMULATOR_HOST"))
            for name in os.environ
        ):
            raise ValueError("Staging rejects emulator and credential-file environment overrides")

    @property
    def local_hosts(self) -> tuple[str, str, str]:
        if self.is_staging or not self.use_emulators:
            raise ValueError("A Local adapter cannot use Staging settings")
        assert self.auth_host is not None and self.firestore_host is not None
        assert self.database_host is not None
        return self.auth_host, self.firestore_host, self.database_host

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.web_origins.split(",")]


def load_settings() -> Settings:
    try:
        # Never merge the checkout's ignored Local .env into a Staging process.
        return Settings(_env_file=None) if os.environ.get("EAZY_ENV") == "staging" else Settings()
    except ValidationError:
        # Pydantic error representations can contain supplied values, including extras.
        raise RuntimeError(
            "Invalid settings. Use explicit Local or Staging configuration."
        ) from None

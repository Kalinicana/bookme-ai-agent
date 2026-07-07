"""Environment and runtime configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .errors import ConfigurationError

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - exercised only without dependency
    load_dotenv = None


SUPPORTED_PROVIDERS = {"openai", "ollama"}


@dataclass(frozen=True)
class Settings:
    llm_provider: str
    openai_api_key: str | None
    openai_model: str
    ollama_model: str
    google_application_credentials: Path
    firebase_project_id: str | None
    report_output_dir: Path
    default_period_days: int

    @classmethod
    def from_env(cls) -> "Settings":
        if load_dotenv:
            load_dotenv()

        provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()
        if provider not in SUPPORTED_PROVIDERS:
            raise ConfigurationError(
                f"Unsupported LLM_PROVIDER '{provider}'. Use openai or ollama.",
            )

        return cls(
            llm_provider=provider,
            openai_api_key=os.getenv("OPENAI_API_KEY") or None,
            openai_model=os.getenv("OPENAI_MODEL", "gpt-5-nano").strip(),
            ollama_model=os.getenv("OLLAMA_MODEL", "llama3.1").strip(),
            google_application_credentials=Path(
                os.getenv(
                    "GOOGLE_APPLICATION_CREDENTIALS",
                    "./secrets/firebase-service-account.json",
                ),
            ),
            firebase_project_id=os.getenv("FIREBASE_PROJECT_ID") or None,
            report_output_dir=Path(os.getenv("REPORT_OUTPUT_DIR", "reports")),
            default_period_days=_parse_positive_int(
                os.getenv("DEFAULT_PERIOD_DAYS"),
                default=30,
                name="DEFAULT_PERIOD_DAYS",
            ),
        )

    def with_provider(self, provider: str | None) -> "Settings":
        if not provider:
            return self

        provider = provider.strip().lower()
        if provider not in SUPPORTED_PROVIDERS:
            raise ConfigurationError(
                f"Unsupported provider '{provider}'. Use openai or ollama.",
            )

        return Settings(
            llm_provider=provider,
            openai_api_key=self.openai_api_key,
            openai_model=self.openai_model,
            ollama_model=self.ollama_model,
            google_application_credentials=self.google_application_credentials,
            firebase_project_id=self.firebase_project_id,
            report_output_dir=self.report_output_dir,
            default_period_days=self.default_period_days,
        )

    def validate_for_firestore(self) -> None:
        if not self.google_application_credentials.exists():
            raise ConfigurationError(
                "Firebase service account file was not found. "
                "Set GOOGLE_APPLICATION_CREDENTIALS in .env and keep the JSON "
                "inside the local secrets/ folder.",
            )

    def validate_for_llm(self) -> None:
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ConfigurationError(
                "OPENAI_API_KEY is required when LLM_PROVIDER=openai. "
                "Set it in .env or run with --no-llm for deterministic output.",
            )


def _parse_positive_int(raw_value: str | None, default: int, name: str) -> int:
    if not raw_value:
        return default

    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be a positive integer.") from exc

    if value <= 0:
        raise ConfigurationError(f"{name} must be a positive integer.")

    return value


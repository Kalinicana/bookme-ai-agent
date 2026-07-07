"""LangChain LLM provider factory."""

from __future__ import annotations

from .config import Settings
from .errors import ConfigurationError


def create_llm(settings: Settings):
    """Create a LangChain chat model for the configured provider."""

    settings.validate_for_llm()

    if settings.llm_provider == "openai":
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:  # pragma: no cover - depends on installed package
            raise ConfigurationError(
                "langchain-openai is not installed. Run: pip install -r requirements.txt",
            ) from exc

        return ChatOpenAI(
            model=settings.openai_model,
            temperature=0,
            api_key=settings.openai_api_key,
        )

    if settings.llm_provider == "ollama":
        try:
            from langchain_ollama import ChatOllama
        except ImportError as exc:  # pragma: no cover - depends on installed package
            raise ConfigurationError(
                "langchain-ollama is not installed. Run: pip install -r requirements.txt",
            ) from exc

        return ChatOllama(model=settings.ollama_model, temperature=0)

    raise ConfigurationError(
        f"Unsupported LLM_PROVIDER '{settings.llm_provider}'. Use openai or ollama.",
    )


"""Application-specific exceptions."""


class BookMeAgentError(Exception):
    """Base exception for predictable agent failures."""


class ConfigurationError(BookMeAgentError):
    """Raised when environment or dependency configuration is invalid."""


class DataSourceError(BookMeAgentError):
    """Raised when Firestore data cannot be loaded."""


class NotFoundError(BookMeAgentError):
    """Raised when a requested entity is not present in loaded data."""


class LLMError(BookMeAgentError):
    """Raised when LLM invocation or parsing fails."""


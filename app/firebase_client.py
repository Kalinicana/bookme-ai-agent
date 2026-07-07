"""Firebase Admin SDK initialization."""

from __future__ import annotations

from functools import lru_cache

from .config import Settings
from .errors import ConfigurationError


@lru_cache(maxsize=1)
def get_firestore_client(credentials_path: str, project_id: str | None):
    """Return a Firestore client initialized with a service account."""

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
    except ImportError as exc:  # pragma: no cover - depends on installed package
        raise ConfigurationError(
            "firebase-admin is not installed. Run: pip install -r requirements.txt",
        ) from exc

    app_options = {"projectId": project_id} if project_id else None

    if not firebase_admin._apps:
        cred = credentials.Certificate(credentials_path)
        firebase_admin.initialize_app(cred, app_options)

    return firestore.client()


def create_firestore_client(settings: Settings):
    settings.validate_for_firestore()
    return get_firestore_client(
        str(settings.google_application_credentials),
        settings.firebase_project_id,
    )


"""Read-only data access for BookMe collections."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Iterable

from .errors import DataSourceError
from .schemas import BookMeDataset


COLLECTIONS = ("users", "salons", "services", "bookings", "favorites")


class FirestoreBookMeRepository:
    """Read BookMe data from Firestore using a privileged read-only client."""

    def __init__(self, firestore_client: Any):
        self._db = firestore_client

    def load_dataset(self) -> BookMeDataset:
        try:
            raw = {
                collection_name: self._read_collection(collection_name)
                for collection_name in COLLECTIONS
            }
        except Exception as exc:  # pragma: no cover - depends on Firebase
            raise DataSourceError(f"Unable to load Firestore data: {exc}") from exc

        return BookMeDataset.model_validate(raw)

    def _read_collection(self, collection_name: str) -> list[dict[str, Any]]:
        docs = self._db.collection(collection_name).stream()
        return [
            {
                "id": doc.id,
                **_normalize_value(doc.to_dict() or {}),
            }
            for doc in docs
        ]


class InMemoryBookMeRepository:
    """Small repository useful for tests and demos."""

    def __init__(self, data: dict[str, Iterable[dict[str, Any]]]):
        self._data = data

    def load_dataset(self) -> BookMeDataset:
        normalized = {
            collection_name: [
                _normalize_value(item) for item in self._data.get(collection_name, [])
            ]
            for collection_name in COLLECTIONS
        }
        return BookMeDataset.model_validate(normalized)


def _normalize_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _normalize_value(inner) for key, inner in value.items()}

    if isinstance(value, list):
        return [_normalize_value(inner) for inner in value]

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    return value


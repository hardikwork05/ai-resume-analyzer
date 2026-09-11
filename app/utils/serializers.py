from collections.abc import Mapping
from datetime import datetime


def isoformat(value: datetime | None) -> str | None:
    """Convert datetimes to stable ISO strings for API responses."""
    return value.isoformat() if value is not None else None


def serialize_mapping(payload: Mapping[str, object]) -> dict[str, object]:
    """Convert a Mongo-like document into a JSON-friendly dictionary."""
    result: dict[str, object] = {}
    for key, value in payload.items():
        if key == "_id":
            result["id"] = str(value)
        elif isinstance(value, datetime):
            result[key] = value.isoformat()
        else:
            result[key] = value
    return result

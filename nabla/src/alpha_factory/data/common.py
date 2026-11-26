"""Dependency-free request errors, time parsing and atomic metadata writes."""
from datetime import datetime, timezone
import json
from pathlib import Path


class DataError(ValueError):
    """Safe, actionable error text: never includes connection details."""


def write_json(path, value):
    """Atomic metadata publication, including when a worker is terminated."""
    path = Path(path)
    temp = path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    temp.replace(path)


def timestamp(value):
    try:
        dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        raise DataError('Use ISO time with UTC offset, e.g. 2024-06-03T10:00:00+03:00') from None
    if dt.tzinfo is None:
        raise DataError('Time must include an explicit UTC offset')
    return dt.astimezone(timezone.utc)

"""Normalized activity schema and row validation for external data adapters."""
import re
from dataclasses import dataclass
from datetime import datetime

from ..models.activity import ACTIVITY_KINDS

MAX_EXTERNAL_ID_LEN = 64
MAX_TITLE_LEN = 150
MAX_COURSE_CODE_LEN = 32
MAX_INSTRUCTOR_LEN = 100
MAX_ROOM_TYPE_LEN = 50


@dataclass(frozen=True)
class ImportedActivity:
    """Canonical activity record produced by any UniversityDataProvider adapter."""

    external_id: str
    title: str
    kind: str
    expected_attendance: int
    start_time: datetime
    end_time: datetime
    source: str
    course_code: str | None = None
    instructor: str | None = None
    required_room_type: str | None = None
    required_equipment: tuple[str, ...] = ()
    row_number: int = 0

    def to_repository_fields(self):
        return {
            "external_id": self.external_id,
            "title": self.title,
            "kind": self.kind,
            "course_code": self.course_code,
            "instructor": self.instructor,
            "expected_attendance": self.expected_attendance,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "source": self.source,
        }


@dataclass(frozen=True)
class ImportRowError:
    """Validation failure for a single row/item in an imported dataset."""

    row_number: int
    external_id: str | None
    errors: dict[str, str]

    def to_dict(self):
        return {
            "row": self.row_number,
            "external_id": self.external_id,
            "errors": dict(self.errors),
        }


@dataclass(frozen=True)
class ParseResult:
    """Combined valid activities and per-row validation errors from a provider."""

    activities: list[ImportedActivity]
    errors: list[ImportRowError]


def _required_text(value, max_len):
    if not isinstance(value, str) or not value.strip():
        return None, "is required"
    cleaned = value.strip()
    if len(cleaned) > max_len:
        return None, f"must be at most {max_len} characters"
    return cleaned, None


def _optional_text(value, max_len, *, lower=False):
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, "must be text"
    cleaned = value.strip()
    if not cleaned:
        return None, None
    if len(cleaned) > max_len:
        return None, f"must be at most {max_len} characters"
    return (cleaned.lower() if lower else cleaned), None


def _parse_attendance(value):
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, "is required"
    if isinstance(value, bool):
        return None, "must be a positive integer"
    if isinstance(value, int):
        count = value
    elif isinstance(value, str):
        try:
            count = int(value.strip())
        except ValueError:
            return None, "must be a positive integer"
    else:
        return None, "must be a positive integer"
    if count <= 0:
        return None, "must be greater than 0"
    return count, None


def _parse_datetime(value):
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.strip())
        except ValueError:
            return None, "must be a valid ISO-8601 datetime (e.g. 2026-12-15T09:00)"
    else:
        return None, "is required"
    if parsed.tzinfo is not None:
        return None, "must be local time without a timezone"
    return parsed, None


def _parse_equipment(value):
    if value is None:
        return (), None
    if isinstance(value, str):
        parts = re.split(r"[;,]", value)
    elif isinstance(value, list):
        if not all(isinstance(item, str) for item in value):
            return (), "must be a list of equipment names"
        parts = value
    else:
        return (), "must be a list of strings or a comma/semicolon-separated string"
    normalized = sorted({item.strip().lower() for item in parts if item.strip()})
    return tuple(normalized), None


def _pick_field(raw, primary, fallback):
    value = raw.get(primary)
    if value is None or value == "":
        return raw.get(fallback)
    return value


def normalize_activity_record(raw, *, source, row_number):
    """Validate and normalize one raw dict into ImportedActivity or ImportRowError."""
    errors = {}

    external_id, err = _required_text(raw.get("external_id"), MAX_EXTERNAL_ID_LEN)
    if err:
        errors["external_id"] = err

    title, err = _required_text(raw.get("title"), MAX_TITLE_LEN)
    if err:
        errors["title"] = err

    raw_kind = raw.get("kind")
    if raw_kind is None or (isinstance(raw_kind, str) and not raw_kind.strip()):
        kind = "lecture"
    elif isinstance(raw_kind, str) and raw_kind.strip().lower() in ACTIVITY_KINDS:
        kind = raw_kind.strip().lower()
    else:
        kind = None
        errors["kind"] = f"must be one of: {', '.join(ACTIVITY_KINDS)}"

    attendance, err = _parse_attendance(raw.get("expected_attendance"))
    if err:
        errors["expected_attendance"] = err

    start_time, err = _parse_datetime(_pick_field(raw, "start_time", "start"))
    if err:
        errors["start_time"] = err

    end_time, err = _parse_datetime(_pick_field(raw, "end_time", "end"))
    if err:
        errors["end_time"] = err

    if start_time and end_time and end_time <= start_time:
        errors["end_time"] = "must be after start_time"

    course_code, err = _optional_text(raw.get("course_code"), MAX_COURSE_CODE_LEN)
    if err:
        errors["course_code"] = err

    instructor, err = _optional_text(raw.get("instructor"), MAX_INSTRUCTOR_LEN)
    if err:
        errors["instructor"] = err

    room_type, err = _optional_text(
        raw.get("required_room_type"), MAX_ROOM_TYPE_LEN, lower=True
    )
    if err:
        errors["required_room_type"] = err

    equipment, err = _parse_equipment(raw.get("required_equipment"))
    if err:
        errors["required_equipment"] = err

    if errors:
        return None, ImportRowError(
            row_number=row_number, external_id=external_id, errors=errors
        )

    return ImportedActivity(
        external_id=external_id,
        title=title,
        kind=kind,
        expected_attendance=attendance,
        start_time=start_time,
        end_time=end_time,
        source=source,
        course_code=course_code,
        instructor=instructor,
        required_room_type=room_type,
        required_equipment=equipment,
        row_number=row_number,
    ), None

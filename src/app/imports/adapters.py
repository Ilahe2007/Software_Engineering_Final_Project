"""Concrete CSV and JSON adapters implementing UniversityDataProvider.

Design pattern: Adapter. Converts heterogeneous external timetable formats
(CSV rows or JSON arrays/objects) into the same ImportedActivity representation.
"""
import csv
import io
import json
from pathlib import Path

from ..errors import ValidationError
from .provider import UniversityDataProvider
from .schema import ImportRowError, ParseResult, normalize_activity_record

BASE_REQUIRED_CSV_COLUMNS = frozenset({"external_id", "title", "expected_attendance"})


class CsvActivityAdapter(UniversityDataProvider):
    """Adapts a CSV timetable export into normalized ImportedActivity records."""

    def __init__(self, content, *, source="csv"):
        self._content = content
        self._source = source

    @classmethod
    def from_file(cls, path, *, source="csv"):
        text = Path(path).read_text(encoding="utf-8-sig")
        return cls(text, source=source)

    @property
    def source_name(self) -> str:
        return self._source

    def load(self) -> ParseResult:
        if not isinstance(self._content, str) or not self._content.strip():
            raise ValidationError({"file": "CSV content must be a non-empty string"})

        cleaned = self._content.lstrip("\ufeff")
        reader = csv.DictReader(io.StringIO(cleaned))
        if not reader.fieldnames:
            raise ValidationError({"file": "CSV file is missing a header row"})

        headers = {name.strip().lower() for name in reader.fieldnames if name is not None}
        missing = sorted(BASE_REQUIRED_CSV_COLUMNS - headers)
        if "start_time" not in headers and "start" not in headers:
            missing.append("start_time")
        if "end_time" not in headers and "end" not in headers:
            missing.append("end_time")
        if missing:
            raise ValidationError(
                {"file": f"CSV is missing required columns: {', '.join(missing)}"}
            )

        activities = []
        errors = []
        for row_number, raw_row in enumerate(reader, start=2):
            normalized_row = {
                key.strip().lower(): value
                for key, value in raw_row.items()
                if key is not None
            }
            if all(val is None or str(val).strip() == "" for val in normalized_row.values()):
                continue

            activity, error = normalize_activity_record(
                normalized_row, source=self._source, row_number=row_number
            )
            if error:
                errors.append(error)
            else:
                activities.append(activity)

        return ParseResult(activities=activities, errors=errors)


class JsonActivityAdapter(UniversityDataProvider):
    """Adapts a JSON timetable payload (list or {'activities': [...]}) into records."""

    def __init__(self, payload, *, source="json"):
        self._payload = payload
        self._source = source

    @classmethod
    def from_file(cls, path, *, source="json"):
        text = Path(path).read_text(encoding="utf-8-sig")
        return cls(text, source=source)

    @property
    def source_name(self) -> str:
        return self._source

    def load(self) -> ParseResult:
        data = self._decode_payload()
        if isinstance(data, dict):
            records = data.get("activities")
            if not isinstance(records, list):
                raise ValidationError(
                    {"activities": "JSON object must contain an 'activities' list"}
                )
        elif isinstance(data, list):
            records = data
        else:
            raise ValidationError(
                {"file": "JSON payload must be a list or an object with 'activities'"}
            )

        activities = []
        errors = []
        for index, item in enumerate(records, start=1):
            if not isinstance(item, dict):
                errors.append(
                    ImportRowError(
                        row_number=index,
                        external_id=None,
                        errors={"row": "must be a JSON object"},
                    )
                )
                continue

            activity, error = normalize_activity_record(
                item, source=self._source, row_number=index
            )
            if error:
                errors.append(error)
            else:
                activities.append(activity)

        return ParseResult(activities=activities, errors=errors)

    def _decode_payload(self):
        if isinstance(self._payload, str):
            if not self._payload.strip():
                raise ValidationError({"file": "JSON content must not be empty"})
            try:
                return json.loads(self._payload)
            except json.JSONDecodeError as exc:
                raise ValidationError({"file": f"Invalid JSON: {exc.msg}"}) from exc
        return self._payload


def get_adapter(fmt, payload):
    """Return the appropriate UniversityDataProvider adapter for 'csv' or 'json'."""
    if not isinstance(fmt, str):
        raise ValidationError({"format": "must be 'csv' or 'json'"})
    normalized = fmt.strip().lower()
    if normalized == "csv":
        return CsvActivityAdapter(payload)
    if normalized == "json":
        return JsonActivityAdapter(payload)
    raise ValidationError({"format": "must be 'csv' or 'json'"})

from datetime import datetime

import pytest

from app.errors import ValidationError
from app.imports import (
    CsvActivityAdapter,
    ImportedActivity,
    JsonActivityAdapter,
    UniversityDataProvider,
    get_adapter,
)

SAMPLE_CSV = (
    "\ufeffexternal_id,title,kind,course_code,instructor,"
    "expected_attendance,start_time,end_time,required_room_type,required_equipment\n"
    "CS-101-L1,Algorithms Lecture,Lecture,CS101,Dr. Ali,80,"
    "2026-12-15T09:00,2026-12-15T11:00,Lecture_Hall,projector; Whiteboard;projector\n"
    ",,,,,,,,,\n"
    "CS-102-T1,Database Lab,,CS102,Prof. Leyla,28,"
    '2026-12-15 13:00:00,2026-12-15 15:00:00,lab,"computers, projector"\n'
)


def test_csv_adapter_parses_valid_rows_and_skips_blank_lines():
    adapter = CsvActivityAdapter(SAMPLE_CSV)
    assert isinstance(adapter, UniversityDataProvider)
    assert adapter.source_name == "csv"

    result = adapter.load()
    assert result.errors == []
    assert len(result.activities) == 2

    first = result.activities[0]
    assert isinstance(first, ImportedActivity)
    assert first.external_id == "CS-101-L1"
    assert first.kind == "lecture"
    assert first.expected_attendance == 80
    assert first.start_time == datetime(2026, 12, 15, 9, 0)
    assert first.end_time == datetime(2026, 12, 15, 11, 0)
    assert first.required_room_type == "lecture_hall"
    assert first.required_equipment == ("projector", "whiteboard")
    assert first.to_repository_fields()["source"] == "csv"

    second = result.activities[1]
    assert second.kind == "lecture"  # blank kind defaults to lecture
    assert second.required_equipment == ("computers", "projector")


def test_csv_adapter_from_file_and_start_end_aliases(tmp_path):
    csv_file = tmp_path / "schedule.csv"
    csv_file.write_text(
        "external_id,title,expected_attendance,start,end\n"
        "EX-1,Midterm Exam,60,2026-12-20T10:00,2026-12-20T12:00\n",
        encoding="utf-8",
    )

    result = CsvActivityAdapter.from_file(csv_file).load()
    assert result.errors == []
    assert len(result.activities) == 1
    assert result.activities[0].external_id == "EX-1"


def test_csv_adapter_rejects_empty_or_missing_columns():
    with pytest.raises(ValidationError):
        CsvActivityAdapter("   ").load()

    with pytest.raises(ValidationError):
        CsvActivityAdapter(123).load()

    with pytest.raises(ValidationError) as exc_info:
        CsvActivityAdapter("external_id,title\nA-1,Only Title\n").load()
    assert "expected_attendance" in exc_info.value.errors["file"]
    assert "start_time" in exc_info.value.errors["file"]
    assert "end_time" in exc_info.value.errors["file"]


def test_json_adapter_supports_array_wrapped_object_and_file(tmp_path):
    records = [
        {
            "external_id": "EX-201",
            "title": "Software Engineering Exam",
            "kind": "exam",
            "course_code": "UE606",
            "instructor": "Dr. Karim",
            "expected_attendance": 95,
            "start": "2026-12-18T14:00",
            "end": "2026-12-18T16:30",
            "required_room_type": "Lecture_Hall",
            "required_equipment": ["Projector", "Microphone", "projector"],
        }
    ]

    from_list = JsonActivityAdapter(records).load()
    assert from_list.errors == []
    assert len(from_list.activities) == 1
    assert from_list.activities[0].required_equipment == ("microphone", "projector")

    from_wrapped = JsonActivityAdapter({"activities": records}).load()
    assert from_wrapped.activities == from_list.activities

    json_file = tmp_path / "activities.json"
    json_file.write_text(
        '{"activities": [{"external_id": "M-1", "title": "Dept Sync", '
        '"expected_attendance": 12, "start_time": "2026-12-19T11:00", '
        '"end_time": "2026-12-19T12:00"}]}',
        encoding="utf-8",
    )
    adapter = JsonActivityAdapter.from_file(json_file)
    assert adapter.source_name == "json"
    loaded = adapter.load()
    assert loaded.errors == []
    assert loaded.activities[0].external_id == "M-1"


def test_json_adapter_rejects_malformed_top_level_payloads():
    for bad in ("", "{not-json", "123", '{"other": []}', '{"activities": "nope"}'):
        with pytest.raises(ValidationError):
            JsonActivityAdapter(bad).load()


def test_adapters_collect_row_errors_without_dropping_valid_rows():
    payload = [
        "not-an-object",
        {
            "external_id": "",
            "title": "x" * 151,
            "kind": "party",
            "course_code": 999,
            "instructor": "y" * 101,
            "expected_attendance": True,
            "start_time": "2026-12-15T10:00+04:00",
            "end_time": "not-a-date",
            "required_room_type": 42,
            "required_equipment": [123],
        },
        {
            "external_id": "BAD-RANGE",
            "title": "Reversed Time",
            "expected_attendance": 0,
            "start_time": datetime(2026, 12, 15, 12, 0),
            "end_time": datetime(2026, 12, 15, 11, 0),
            "required_equipment": 55,
        },
        {
            "external_id": "OK-1",
            "title": "Valid Tutorial",
            "kind": "tutorial",
            "expected_attendance": "25",
            "start_time": "2026-12-15T15:00",
            "end_time": "2026-12-15T16:30",
        },
    ]

    result = JsonActivityAdapter(payload).load()
    assert len(result.activities) == 1
    assert result.activities[0].external_id == "OK-1"
    assert len(result.errors) == 3

    assert result.errors[0].to_dict() == {
        "row": 1,
        "external_id": None,
        "errors": {"row": "must be a JSON object"},
    }
    second_errs = result.errors[1].errors
    assert set(second_errs) == {
        "external_id",
        "title",
        "kind",
        "course_code",
        "instructor",
        "expected_attendance",
        "start_time",
        "end_time",
        "required_room_type",
        "required_equipment",
    }
    third_errs = result.errors[2].errors
    assert third_errs["expected_attendance"] == "must be greater than 0"
    assert third_errs["end_time"] == "must be after start_time"
    assert "required_equipment" in third_errs


def test_csv_adapter_collects_bad_row_alongside_good_row():
    bad_csv = (
        "external_id,title,expected_attendance,start_time,end_time\n"
        "BAD-1,Bad Attendance,abc,2026-12-15T09:00,2026-12-15T10:00\n"
        "GOOD-1,Good Lecture,40,2026-12-15T10:00,2026-12-15T11:00\n"
    )
    result = CsvActivityAdapter(bad_csv).load()
    assert len(result.activities) == 1
    assert result.activities[0].external_id == "GOOD-1"
    assert len(result.errors) == 1
    assert result.errors[0].row_number == 2
    assert result.errors[0].external_id == "BAD-1"


def test_get_adapter_factory_and_edge_cases():
    assert isinstance(get_adapter("CSV", SAMPLE_CSV), CsvActivityAdapter)
    assert isinstance(get_adapter("json", "[]"), JsonActivityAdapter)

    for bad_fmt in ("xml", "", None, 123):
        with pytest.raises(ValidationError):
            get_adapter(bad_fmt, "[]")

    # Non-string/missing values in optional and required fields
    result = JsonActivityAdapter(
        [
            {
                "external_id": "x" * 65,
                "title": "Edge",
                "expected_attendance": 10.5,
                "start_time": "",
                "end_time": None,
            },
            {
                "external_id": "EDGE-2",
                "title": "Missing Attendance",
                "expected_attendance": None,
                "start_time": "2026-12-15T09:00",
                "end_time": "2026-12-15T10:00",
            },
        ]
    ).load()
    assert result.activities == []
    assert len(result.errors) == 2

import io

import pytest

from app.imports import CsvActivityAdapter, SyncService
from app.repositories import ActivityRepository

SYNC_URL = "/api/v1/admin/sync"

CSV_INITIAL = (
    "external_id,title,kind,course_code,instructor,"
    "expected_attendance,start_time,end_time,required_room_type,required_equipment\n"
    "CS-101-L1,Algorithms Lecture,lecture,CS101,Dr. Ali,80,"
    "2027-02-15T09:00,2027-02-15T11:00,lecture_hall,projector\n"
    "CS-102-T1,Algorithms Lab,tutorial,CS101,Prof. Leyla,25,"
    '2027-02-15T13:00,2027-02-15T15:00,lab,"computers; projector"\n'
)

CSV_UPDATED = (
    "external_id,title,kind,course_code,instructor,"
    "expected_attendance,start_time,end_time,required_room_type,required_equipment\n"
    "CS-101-L1,Algorithms Lecture (Updated),lecture,CS101,Dr. Ali,95,"
    "2027-02-15T09:00,2027-02-15T11:00,lecture_hall,projector\n"
    "CS-103-E1,Final Exam,exam,CS101,Dr. Ali,100,"
    "2027-02-20T10:00,2027-02-20T12:00,lecture_hall,projector\n"
)


def test_sync_requires_admin_role(client, student_headers, teacher_headers):
    assert client.post(SYNC_URL, json={"activities": []}).status_code == 401
    assert (
        client.post(SYNC_URL, json={"activities": []}, headers=student_headers).status_code
        == 403
    )
    assert (
        client.post(SYNC_URL, json={"activities": []}, headers=teacher_headers).status_code
        == 403
    )


def test_sync_csv_file_upload_creates_and_resync_updates_idempotently(
    client, seeded, admin_headers
):
    first = client.post(
        SYNC_URL,
        data={"file": (io.BytesIO(CSV_INITIAL.encode("utf-8")), "timetable.csv")},
        content_type="multipart/form-data",
        headers=admin_headers,
    )
    assert first.status_code == 200
    assert first.get_json() == {
        "source": "csv",
        "counts": {"created": 2, "updated": 0, "failed": 0},
        "errors": [],
    }

    repo = ActivityRepository()
    assert repo.count() == 2
    lab_activity = repo.get_by_external_id("CS-102-T1")
    assert lab_activity.required_room_type.name == "lab"
    assert [eq.name for eq in lab_activity.required_equipment] == ["computers", "projector"]

    second = client.post(
        SYNC_URL,
        data={"file": (io.BytesIO(CSV_UPDATED.encode("utf-8")), "timetable.csv")},
        content_type="multipart/form-data",
        headers=admin_headers,
    )
    assert second.status_code == 200
    assert second.get_json() == {
        "source": "csv",
        "counts": {"created": 1, "updated": 1, "failed": 0},
        "errors": [],
    }
    assert repo.count() == 3
    updated_lecture = repo.get_by_external_id("CS-101-L1")
    assert updated_lecture.title == "Algorithms Lecture (Updated)"
    assert updated_lecture.expected_attendance == 95


def test_sync_json_file_upload_and_format_override(client, seeded, admin_headers):
    payload = (
        '{"activities": [{"external_id": "J-1", "title": "Databases", '
        '"expected_attendance": 40, "start_time": "2027-02-16T09:00", '
        '"end_time": "2027-02-16T10:30", "required_room_type": "lecture_hall", '
        '"required_equipment": ["projector"]}]}'
    )
    response = client.post(
        SYNC_URL,
        data={
            "file": (io.BytesIO(payload.encode("utf-8")), "export.txt"),
            "format": "json",
        },
        content_type="multipart/form-data",
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.get_json() == {
        "source": "json",
        "counts": {"created": 1, "updated": 0, "failed": 0},
        "errors": [],
    }


def test_sync_accepts_json_body_envelope_and_raw_csv(client, seeded, admin_headers):
    # Direct JSON payload
    res_json = client.post(
        SYNC_URL,
        json={
            "activities": [
                {
                    "external_id": "BODY-1",
                    "title": "Software Engineering",
                    "kind": "lecture",
                    "expected_attendance": 60,
                    "start_time": "2027-02-17T10:00",
                    "end_time": "2027-02-17T12:00",
                }
            ]
        },
        headers=admin_headers,
    )
    assert res_json.status_code == 200
    assert res_json.get_json()["counts"] == {"created": 1, "updated": 0, "failed": 0}

    # JSON content envelope with CSV text
    res_env = client.post(
        SYNC_URL,
        json={"format": "csv", "content": CSV_INITIAL},
        headers=admin_headers,
    )
    assert res_env.status_code == 200
    assert res_env.get_json()["counts"] == {"created": 2, "updated": 0, "failed": 0}

    # Raw text/csv request body
    res_raw = client.post(
        SYNC_URL,
        data=CSV_INITIAL.encode("utf-8"),
        content_type="text/csv",
        headers=admin_headers,
    )
    assert res_raw.status_code == 200
    assert res_raw.get_json()["counts"] == {"created": 0, "updated": 2, "failed": 0}


def test_sync_reports_parse_and_reference_errors_without_dropping_valid_rows(
    client, seeded, admin_headers
):
    payload = [
        {
            "external_id": "GOOD-1",
            "title": "Valid Lecture",
            "expected_attendance": 30,
            "start_time": "2027-02-18T09:00",
            "end_time": "2027-02-18T10:30",
            "required_room_type": "lecture_hall",
            "required_equipment": ["projector"],
        },
        {
            "external_id": "BAD-PARSE",
            "title": "Bad Attendance",
            "expected_attendance": -5,
            "start_time": "2027-02-18T11:00",
            "end_time": "2027-02-18T12:00",
        },
        {
            "external_id": "BAD-REF",
            "title": "Unknown Room Type and Equipment",
            "expected_attendance": 20,
            "start_time": "2027-02-18T13:00",
            "end_time": "2027-02-18T14:00",
            "required_room_type": "auditorium",
            "required_equipment": ["projector", "laser_scanner"],
        },
    ]

    response = client.post(SYNC_URL, json=payload, headers=admin_headers)
    assert response.status_code == 200
    body = response.get_json()
    assert body["counts"] == {"created": 1, "updated": 0, "failed": 2}
    assert [err["row"] for err in body["errors"]] == [2, 3]
    assert body["errors"][0]["external_id"] == "BAD-PARSE"
    assert body["errors"][1]["external_id"] == "BAD-REF"
    assert "auditorium" in body["errors"][1]["errors"]["required_room_type"]
    assert "laser_scanner" in body["errors"][1]["errors"]["required_equipment"]

    repo = ActivityRepository()
    assert repo.count() == 1
    assert repo.get_by_external_id("GOOD-1") is not None


def test_sync_rejects_invalid_uploads_and_payloads(client, admin_headers):
    # Missing file in multipart request
    assert (
        client.post(SYNC_URL, data={}, content_type="multipart/form-data", headers=admin_headers)
        .status_code
        == 400
    )

    # Unsupported extension
    assert (
        client.post(
            SYNC_URL,
            data={"file": (io.BytesIO(b"hello"), "data.xml")},
            content_type="multipart/form-data",
            headers=admin_headers,
        ).status_code
        == 400
    )

    # Empty file
    assert (
        client.post(
            SYNC_URL,
            data={"file": (io.BytesIO(b""), "empty.csv")},
            content_type="multipart/form-data",
            headers=admin_headers,
        ).status_code
        == 400
    )

    # Non-UTF-8 file
    assert (
        client.post(
            SYNC_URL,
            data={"file": (io.BytesIO(b"\xff\xfe\x00"), "broken.csv")},
            content_type="multipart/form-data",
            headers=admin_headers,
        ).status_code
        == 400
    )

    # Oversized file (> 5 MB)
    oversized = b"a" * (5 * 1024 * 1024 + 1)
    assert (
        client.post(
            SYNC_URL,
            data={"file": (io.BytesIO(oversized), "huge.csv")},
            content_type="multipart/form-data",
            headers=admin_headers,
        ).status_code
        == 400
    )

    # Malformed JSON body
    assert (
        client.post(
            SYNC_URL, data="{bad", content_type="application/json", headers=admin_headers
        ).status_code
        == 400
    )

    # Unsupported content type
    assert (
        client.post(
            SYNC_URL, data="plain", content_type="text/plain", headers=admin_headers
        ).status_code
        == 400
    )


def test_sync_service_rolls_back_on_database_failure(app, seeded, monkeypatch):
    repo = ActivityRepository()

    def boom():
        raise RuntimeError("disk full")

    monkeypatch.setattr(repo, "save", boom)

    with pytest.raises(RuntimeError, match="disk full"):
        SyncService(activity_repo=repo).sync(CsvActivityAdapter(CSV_INITIAL))

    assert ActivityRepository().count() == 0


def test_swagger_spec_includes_admin_sync(client):
    spec = client.get("/apispec_1.json")
    assert spec.status_code == 200
    assert "/api/v1/admin/sync" in spec.get_json()["paths"]

import io

from app.seed import SAMPLE_CSV_PATH, SAMPLE_JSON_PATH, seed_catalog

ACTIVITIES_URL = "/api/v1/admin/activities"
SYNC_URL = "/api/v1/admin/sync"


def test_admin_activities_endpoints_require_admin_role(client, student_headers, teacher_headers):
    for url in (ACTIVITIES_URL, f"{ACTIVITIES_URL}/1"):
        assert client.get(url).status_code == 401
        assert client.get(url, headers=student_headers).status_code == 403
        assert client.get(url, headers=teacher_headers).status_code == 403


def test_admin_activities_filters_and_single_lookup(client, seeded, admin_headers):
    payload = [
        {
            "external_id": "ACT-1",
            "title": "Algorithms Lecture",
            "kind": "lecture",
            "course_code": "CS101",
            "expected_attendance": 60,
            "start_time": "2027-03-01T09:00",
            "end_time": "2027-03-01T11:00",
            "required_room_type": "lecture_hall",
            "required_equipment": ["projector"],
        },
        {
            "external_id": "ACT-2",
            "title": "Database Exam",
            "kind": "exam",
            "course_code": "CS202",
            "expected_attendance": 25,
            "start_time": "2027-03-02T14:00",
            "end_time": "2027-03-02T16:00",
            "required_room_type": "lab",
            "required_equipment": ["computers"],
        },
    ]
    assert client.post(SYNC_URL, json=payload, headers=admin_headers).status_code == 200

    all_resp = client.get(ACTIVITIES_URL, headers=admin_headers)
    assert all_resp.status_code == 200
    all_data = all_resp.get_json()
    assert all_data["total"] == 2
    assert [item["external_id"] for item in all_data["activities"]] == ["ACT-1", "ACT-2"]

    # Combined filters
    exam_resp = client.get(
        f"{ACTIVITIES_URL}?kind=exam&status=draft&source=json&course_code=cs202&unassigned=true",
        headers=admin_headers,
    )
    assert exam_resp.status_code == 200
    assert [item["external_id"] for item in exam_resp.get_json()["activities"]] == ["ACT-2"]

    # Time window filter
    window_resp = client.get(
        f"{ACTIVITIES_URL}?start=2027-03-01T08:00&end=2027-03-01T12:00&unassigned=false",
        headers=admin_headers,
    )
    assert window_resp.status_code == 200
    assert [item["external_id"] for item in window_resp.get_json()["activities"]] == ["ACT-1"]

    # Single record lookup + 404
    first_id = all_data["activities"][0]["id"]
    single = client.get(f"{ACTIVITIES_URL}/{first_id}", headers=admin_headers)
    assert single.status_code == 200
    assert single.get_json()["external_id"] == "ACT-1"

    assert client.get(f"{ACTIVITIES_URL}/99999", headers=admin_headers).status_code == 404


def test_admin_activities_rejects_invalid_query_parameters(client, admin_headers):
    bad_query = (
        f"{ACTIVITIES_URL}?kind=party&status=archived&room_id=abc"
        "&unassigned=maybe&start=not-a-date&end=2027-03-01T10:00+04:00"
    )
    resp = client.get(bad_query, headers=admin_headers)
    assert resp.status_code == 400
    details = resp.get_json()["details"]
    assert set(details) == {"kind", "status", "room_id", "unassigned", "start", "end"}

    # Non-positive room_id and reversed start/end
    resp2 = client.get(
        f"{ACTIVITIES_URL}?room_id=0&start=2027-03-01T12:00&end=2027-03-01T10:00",
        headers=admin_headers,
    )
    assert resp2.status_code == 400
    details2 = resp2.get_json()["details"]
    assert set(details2) == {"room_id", "end"}


def test_e2e_import_schedule_publish_updates_availability(app, client, admin_headers):
    # 1. Prepare UFAZ room catalog
    seed_catalog()

    # 2. Import both official UFAZ sample files through POST /api/v1/admin/sync
    csv_bytes = SAMPLE_CSV_PATH.read_bytes()
    csv_resp = client.post(
        SYNC_URL,
        data={"file": (io.BytesIO(csv_bytes), "sample_activities.csv")},
        content_type="multipart/form-data",
        headers=admin_headers,
    )
    assert csv_resp.status_code == 200
    assert csv_resp.get_json()["counts"] == {"created": 12, "updated": 0, "failed": 0}

    json_bytes = SAMPLE_JSON_PATH.read_bytes()
    json_resp = client.post(
        SYNC_URL,
        data={"file": (io.BytesIO(json_bytes), "sample_activities.json")},
        content_type="multipart/form-data",
        headers=admin_headers,
    )
    assert json_resp.status_code == 200
    assert json_resp.get_json()["counts"] == {"created": 6, "updated": 0, "failed": 0}

    # 3. Verify all 18 activities are visible as unassigned drafts
    drafts_resp = client.get(
        f"{ACTIVITIES_URL}?status=draft&unassigned=true", headers=admin_headers
    )
    assert drafts_resp.status_code == 200
    assert drafts_resp.get_json()["total"] == 18

    # Before publishing, AMP-101 is free during the L0 Math lecture slot
    before_avail = client.get(
        "/api/v1/availability?start=2027-02-15T09:00&end=2027-02-15T11:00"
    )
    assert before_avail.status_code == 200
    assert "AMP-101" in before_avail.get_data(as_text=True)

    # 4. Generate and publish the academic schedule
    gen_resp = client.post("/api/v1/admin/schedule/generate", headers=admin_headers)
    assert gen_resp.status_code == 201
    draft = gen_resp.get_json()
    assert len(draft["assignments"]) == 18
    assert not draft["conflicts"]

    pub_resp = client.post(
        "/api/v1/admin/schedule/publish",
        json={"schedule_id": draft["schedule_id"]},
        headers=admin_headers,
    )
    assert pub_resp.status_code == 200

    # 5. Verify published activities have rooms and filter cleanly by room_id
    published_resp = client.get(f"{ACTIVITIES_URL}?status=published", headers=admin_headers)
    assert published_resp.status_code == 200
    published = published_resp.get_json()
    assert published["total"] == 18

    l0_math = next(
        item for item in published["activities"] if item["external_id"] == "UFAZ-L0-MATH-L1"
    )
    assert l0_math["room_code"] == "AMP-101"
    room_id = l0_math["room_id"]

    by_room = client.get(f"{ACTIVITIES_URL}?room_id={room_id}", headers=admin_headers)
    assert by_room.status_code == 200
    assert any(
        item["external_id"] == "UFAZ-L0-MATH-L1" for item in by_room.get_json()["activities"]
    )

    # 6. Public availability now blocks AMP-101 during 2027-02-15 09:00-11:00
    after_avail = client.get(
        "/api/v1/availability?start=2027-02-15T09:00&end=2027-02-15T11:00"
    )
    assert after_avail.status_code == 200
    assert "AMP-101" not in after_avail.get_data(as_text=True)

    room_day = client.get(f"/api/v1/rooms/{room_id}/availability?date=2027-02-15")
    assert room_day.status_code == 200
    room_day_text = room_day.get_data(as_text=True)
    assert "09:00" in room_day_text
    assert "11:00" in room_day_text

    # 7. Re-syncing the CSV updates records idempotently without duplicates or losing status
    resync = client.post(
        SYNC_URL,
        data={"file": (io.BytesIO(csv_bytes), "sample_activities.csv")},
        content_type="multipart/form-data",
        headers=admin_headers,
    )
    assert resync.status_code == 200
    assert resync.get_json()["counts"] == {"created": 0, "updated": 12, "failed": 0}

    refreshed = client.get(f"{ACTIVITIES_URL}/{l0_math['id']}", headers=admin_headers)
    assert refreshed.status_code == 200
    assert refreshed.get_json()["status"] == "published"
    assert client.get(ACTIVITIES_URL, headers=admin_headers).get_json()["total"] == 18


def test_swagger_spec_includes_admin_activities(client):
    spec = client.get("/apispec_1.json")
    assert spec.status_code == 200
    paths = spec.get_json()["paths"]
    assert "/api/v1/admin/activities" in paths
    assert "/api/v1/admin/activities/{activity_id}" in paths

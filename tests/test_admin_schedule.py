from datetime import datetime, timedelta

import pytest

from app.extensions import db
from app.models import Activity, Booking

BASE = "/api/v1/admin/schedule"


def _activity(start, attendance=100, title="Software Engineering"):
    activity = Activity(
        title=title,
        start_time=start,
        end_time=start + timedelta(hours=1),
        expected_attendance=attendance,
    )
    db.session.add(activity)
    db.session.commit()
    return activity


def _start():
    return (datetime.now() + timedelta(days=2)).replace(hour=10, minute=0, second=0, microsecond=0)


def _booking(user_id, room_id, start):
    db.session.add(Booking(
        user_id=user_id, room_id=room_id, title="Existing booking", attendees=10,
        start_time=start, end_time=start + timedelta(hours=1), status="confirmed",
    ))
    db.session.commit()


@pytest.mark.parametrize(("method", "path"), [
    ("POST", "/generate"), ("GET", "/conflicts"), ("POST", "/publish"),
    ("PATCH", "/1/assignments/1"),
])
def test_schedule_routes_require_admin(client, student_headers, method, path):
    assert client.open(BASE + path, method=method).status_code == 401
    assert client.open(BASE + path, method=method, headers=student_headers).status_code == 403


def test_generate_review_and_publish(client, app, seeded, admin_headers, admin_user):
    start = _start()
    activity = _activity(start)
    activity_id = activity.id
    events = []

    def observe(event):
        events.append((event, db.session.get(Activity, activity_id).status))

    app.extensions["event_publisher"].subscribe("SchedulePublished", observe)
    response = client.post(BASE + "/generate", headers=admin_headers)
    assert response.status_code == 201
    draft = response.get_json()
    schedule_id = draft["schedule_id"]
    assert draft["status"] == "draft"
    assert draft["assignments"] == [{"activity_id": activity_id, "room_id": seeded["A-101"]}]
    assert draft["runtime_seconds"] >= 0
    assert activity.status == "draft"
    assert activity.room_id is None
    assert not events

    review = client.get(BASE + "/conflicts", query_string={"schedule_id": schedule_id}, headers=admin_headers)
    assert review.get_json()["conflicts"] == []

    publish = client.post(BASE + "/publish", json={"schedule_id": schedule_id}, headers=admin_headers)
    assert publish.status_code == 200
    assert publish.get_json() == {"schedule_id": schedule_id, "status": "published", "assignment_count": 1}
    assert activity.room_id == seeded["A-101"]
    [(event, visible_status)] = events
    assert visible_status == "published"
    assert event.actor_user_id == admin_user.id
    assert event.payload["schedule"] == {"id": schedule_id, "assignment_count": 1}

    sources = app.extensions["busy_sources"]
    assert any(slot.title == activity.title for source in sources
               for slot in source.busy_slots([activity.room_id], activity.start_time, activity.end_time))
    retry = client.post(BASE + "/publish", json={"schedule_id": schedule_id}, headers=admin_headers)
    assert retry.status_code == 409
    assert len(events) == 1

    booking = client.post("/api/v1/bookings", headers=admin_headers, json={
        "room_id": activity.room_id, "title": "Overlapping booking", "attendees": 10,
        "start": start.isoformat(timespec="minutes"),
        "end": (start + timedelta(hours=1)).isoformat(timespec="minutes"),
    })
    assert booking.status_code == 409


def test_generation_reports_booked_room_and_refuses_partial_publish(client, seeded, admin_headers, admin_user):
    start = _start()
    activity = _activity(start)
    _booking(admin_user.id, seeded["A-101"], start)
    draft = client.post(BASE + "/generate", headers=admin_headers).get_json()
    assert draft["unassigned_activity_ids"] == [activity.id]
    response = client.get(
        BASE + "/conflicts", query_string={"schedule_id": draft["schedule_id"]}, headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.get_json()["conflicts"][0] == {
        "activity_id": activity.id,
        "room_rejections": [
            {"room_id": seeded["A-101"], "reasons": ["occupied"]},
            {"room_id": seeded["B-204"], "reasons": ["insufficient_capacity"]},
            {"room_id": seeded["B-205"], "reasons": ["insufficient_capacity"]},
        ],
    }
    assert client.post(
        BASE + "/publish", json={"schedule_id": draft["schedule_id"]}, headers=admin_headers,
    ).status_code == 409
    assert activity.status == "draft"


def test_publish_rolls_back_when_a_room_was_booked_after_generation(client, seeded, admin_headers, admin_user):
    start = _start()
    first = _activity(start)
    second = _activity(start + timedelta(hours=1))
    draft = client.post(BASE + "/generate", headers=admin_headers).get_json()
    _booking(admin_user.id, seeded["A-101"], second.start_time)

    response = client.post(BASE + "/publish", json={"schedule_id": draft["schedule_id"]}, headers=admin_headers)
    assert response.status_code == 409
    assert first.status == second.status == "draft"
    assert first.room_id is second.room_id is None
    review = client.get(
        BASE + "/conflicts", query_string={"schedule_id": draft["schedule_id"]}, headers=admin_headers,
    )
    assert review.get_json()["status"] == "draft"


def test_publish_rejects_changed_activity(client, seeded, admin_headers):
    activity = _activity(_start())
    draft = client.post(BASE + "/generate", headers=admin_headers).get_json()
    activity.expected_attendance += 1
    db.session.commit()

    response = client.post(BASE + "/publish", json={"schedule_id": draft["schedule_id"]}, headers=admin_headers)
    assert response.status_code == 409
    assert activity.status == "draft"


def test_schedule_validates_ids_and_handles_empty_generation(client, admin_headers):
    assert client.post(BASE + "/generate", headers=admin_headers).status_code == 409
    assert client.get(BASE + "/conflicts", headers=admin_headers).status_code == 400
    assert client.get(BASE + "/conflicts?schedule_id=1", headers=admin_headers).status_code == 404
    assert client.post(BASE + "/publish", json={"schedule_id": True}, headers=admin_headers).status_code == 400
    assert client.post(BASE + "/publish", json={"schedule_id": 1}, headers=admin_headers).status_code == 404


def test_move_frees_large_room_and_only_publishes_on_confirmation(client, seeded, admin_headers):
    small = _activity(_start(), attendance=20)
    large = _activity(small.start_time)
    draft = client.post(BASE + "/generate", headers=admin_headers).get_json()
    assert draft["unassigned_activity_ids"] == [large.id]
    schedule_id = draft["schedule_id"]
    path = f"{BASE}/{schedule_id}/assignments/{small.id}"
    move = {"room_id": seeded["B-204"]}
    response = client.patch(path, json=move, headers=admin_headers)
    assert response.status_code == 200
    assert response.json["conflicts"] == []
    assert small.room_id is large.room_id is None
    assert small.status == large.status == "draft"
    assert client.post(BASE + "/publish", json={"schedule_id": schedule_id}, headers=admin_headers).status_code == 200
    assert (small.room_id, large.room_id) == (seeded["B-204"], seeded["A-101"])
    assert client.patch(path, json=move, headers=admin_headers).status_code == 409


def test_invalid_move_leaves_original_draft_publishable(client, seeded, admin_headers, admin_user):
    first = _activity(_start(), attendance=28)
    second = _activity(first.start_time, attendance=20)
    schedule_id = client.post(BASE + "/generate", headers=admin_headers).json["schedule_id"]
    path = f"{BASE}/{schedule_id}/assignments/{first.id}"
    for room_id, status in [(True, 400), (0, 400), (99999, 409), (seeded["B-205"], 409), (seeded["B-204"], 409)]:
        assert client.patch(path, json={"room_id": room_id}, headers=admin_headers).status_code == status
    move = {"room_id": seeded["B-205"]}
    assert client.patch(f"{BASE}/{schedule_id}/assignments/999", json=move, headers=admin_headers).status_code == 404
    _booking(admin_user.id, seeded["B-205"], first.start_time)
    assert client.patch(
        f"{BASE}/{schedule_id}/assignments/{second.id}", json=move, headers=admin_headers,
    ).status_code == 409
    assert client.post(BASE + "/publish", json={"schedule_id": schedule_id}, headers=admin_headers).status_code == 200
    assert (first.room_id, second.room_id) == (seeded["A-101"], seeded["B-204"])

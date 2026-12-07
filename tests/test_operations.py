"""Integration tests for notification, audit, and utilization endpoints."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app.events import DomainEvent, get_event_publisher
from app.extensions import db
from app.models import Activity, AuditRecord, Booking, Notification, RoomType, ScheduleNotification
from app.repositories.event_record_repository import EventRecordRepository

BOOKINGS = "/api/v1/bookings"
NOTIFICATIONS = "/api/v1/notifications/me"
AUDIT_LOG = "/api/v1/admin/audit-log"
STATS = "/api/v1/admin/stats"
SCHEDULE = "/api/v1/admin/schedule"


@pytest.fixture
def day():
    return date.today() + timedelta(days=3)


def _book(client, headers, room_id, day):
    return client.post(BOOKINGS, headers=headers, json={
        "room_id": room_id,
        "title": "Robotics club",
        "attendees": 5,
        "start": f"{day}T10:00",
        "end": f"{day}T12:00",
    })


def _activity(day, start, end, **fields):
    return Activity(
        title="Software Engineering",
        expected_attendance=5,
        start_time=datetime.fromisoformat(f"{day}T{start}"),
        end_time=datetime.fromisoformat(f"{day}T{end}"),
        **fields,
    )


def test_operations_access_requires_login_or_admin(client, student_headers):
    for path in (NOTIFICATIONS, AUDIT_LOG, STATS):
        assert client.get(path).status_code == 401
    for path in (AUDIT_LOG, STATS):
        assert client.get(path, headers=student_headers).status_code == 403
    assert client.get(NOTIFICATIONS, headers=student_headers).get_json()["notifications"] == []


def test_inbox_paginates_booking_and_schedule_notifications_together(
    client, student_user, student_headers, admin_user,
):
    occurred_at = datetime(2030, 12, 2, 10)
    db.session.add_all([
        Notification(user_id=student_user.id, event_id="a", event_type="BookingCreated",
                     occurred_at=occurred_at, booking_id=12, message="Booking confirmed"),
        ScheduleNotification(user_id=student_user.id, event_id="b", occurred_at=occurred_at,
                             schedule_id=34, message="Schedule published"),
        ScheduleNotification(user_id=admin_user.id, event_id="c", occurred_at=occurred_at,
                             schedule_id=56, message="Another user's notification"),
    ])
    db.session.commit()

    first = client.get(NOTIFICATIONS, headers=student_headers, query_string={"limit": 1})
    assert first.get_json()["notifications"] == [{
        "event_id": "b", "event_type": "SchedulePublished", "occurred_at": "2030-12-02T10:00:00Z",
        "schedule_id": 34, "message": "Schedule published",
    }]
    second = client.get(NOTIFICATIONS, headers=student_headers, query_string={"limit": 1, "offset": 1})
    assert second.get_json()["notifications"] == [{
        "event_id": "a", "event_type": "BookingCreated", "occurred_at": "2030-12-02T10:00:00Z",
        "booking_id": 12, "message": "Booking confirmed",
    }]
    assert client.get(NOTIFICATIONS, headers=student_headers).get_json()["count"] == 2


def test_booking_events_notify_owner_and_record_actor(
    client,
    seeded,
    student_headers,
    admin_headers,
    student_user,
    admin_user,
    day,
):
    room_id = seeded["B-204"]
    response = _book(client, student_headers, room_id, day)
    assert response.status_code == 201
    booking_id = response.get_json()["id"]
    assert _book(client, student_headers, room_id, day).status_code == 409
    assert client.delete(f"{BOOKINGS}/{booking_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"{BOOKINGS}/{booking_id}", headers=admin_headers).status_code == 409

    owner = client.get(NOTIFICATIONS, headers=student_headers).get_json()
    assert owner["count"] == 2
    cancelled, created = owner["notifications"]
    assert (cancelled["event_type"], created["event_type"]) == ("BookingCancelled", "BookingCreated")
    assert cancelled["booking_id"] == created["booking_id"] == booking_id
    assert "Robotics club" in cancelled["message"]
    assert client.get(NOTIFICATIONS, headers=admin_headers).get_json()["notifications"] == []

    page = {"limit": 1, "offset": 1}
    assert client.get(NOTIFICATIONS, headers=student_headers, query_string=page).get_json() == {
        "count": 1, "limit": 1, "offset": 1, "notifications": [created],
    }
    audit = client.get(AUDIT_LOG, headers=admin_headers).get_json()
    assert audit["count"] == 2
    cancelled_audit, created_audit = audit["records"]
    assert cancelled_audit["event_id"] == cancelled["event_id"]
    assert created_audit["event_id"] == created["event_id"]
    assert cancelled_audit["actor_user_id"] == admin_user.id
    assert created_audit["actor_user_id"] == student_user.id
    assert cancelled_audit["details"] == created_audit["details"] == {
        "booking": {"id": booking_id, "room_id": room_id, "user_id": student_user.id},
    }
    assert client.get(AUDIT_LOG, headers=admin_headers, query_string=page).get_json()["records"] == [created_audit]


def test_replayed_event_is_stored_once_and_audit_keeps_only_approved_fields(
    client, seeded, student_user, student_headers, admin_headers, caplog,
):
    event = DomainEvent(
        "BookingCreated",
        student_user.id,
        {
            "booking": {
                "id": 10,
                "user_id": student_user.id,
                "room_id": seeded["B-204"],
                "title": "Robotics club",
                "start": "2030-12-02T10:00",
                "end": "2030-12-02T12:00",
                "attendees": 5,
                "token": "excluded",
            },
        },
        occurred_at=datetime(2030, 12, 2, 14, tzinfo=timezone(timedelta(hours=4))),
    )
    publisher = get_event_publisher()
    publisher.publish(event)
    publisher.publish(event)

    [notification] = client.get(NOTIFICATIONS, headers=student_headers).get_json()["notifications"]
    [record] = client.get(AUDIT_LOG, headers=admin_headers).get_json()["records"]
    assert record["event_id"] == notification["event_id"] == event.event_id
    assert record["occurred_at"] == notification["occurred_at"] == "2030-12-02T10:00:00Z"
    assert record["details"] == {"booking": {"id": 10, "user_id": student_user.id, "room_id": seeded["B-204"]}}
    assert "Domain event listener failed" not in caplog.text


def test_schedule_publication_is_audited(client, seeded, admin_headers, admin_user, day):
    db.session.add(_activity(day, "10:00", "12:00"))
    db.session.commit()
    generated = client.post(f"{SCHEDULE}/generate", headers=admin_headers)
    assert generated.status_code == 201
    schedule_id = generated.get_json()["schedule_id"]
    assert client.get(AUDIT_LOG, headers=admin_headers).get_json()["records"] == []

    response = client.post(f"{SCHEDULE}/publish", headers=admin_headers, json={"schedule_id": schedule_id})
    assert response.status_code == 200
    [record] = client.get(AUDIT_LOG, headers=admin_headers).get_json()["records"]
    assert record["event_type"] == "SchedulePublished"
    assert record["actor_user_id"] == admin_user.id
    assert record["details"] == {"schedule": {"id": schedule_id, "assignment_count": 1}}
    assert client.get(NOTIFICATIONS, headers=admin_headers).get_json()["notifications"] == []


def test_listener_database_failure_preserves_booking_and_other_listener(
    client, seeded, student_headers, admin_headers, day, monkeypatch, caplog,
):
    save = EventRecordRepository.add_once
    request_session = db.session()

    def fail_audit_write(repository, record, identity):
        if isinstance(record, AuditRecord):
            assert db.session() is not request_session
            db.session.add(RoomType(name="lab"))
            db.session.flush()  # Unique violation leaves only the listener session failed.
        save(repository, record, identity)

    monkeypatch.setattr(EventRecordRepository, "add_once", fail_audit_write)
    response = _book(client, student_headers, seeded["B-204"], day)
    assert response.status_code == 201
    booking_id = response.get_json()["id"]
    assert db.session.get(Booking, booking_id).status == "confirmed"
    [notification] = client.get(NOTIFICATIONS, headers=student_headers).get_json()["notifications"]
    assert notification["booking_id"] == booking_id
    assert client.get(AUDIT_LOG, headers=admin_headers).get_json()["records"] == []
    assert "Domain event listener failed: event_type=BookingCreated" in caplog.text


def test_stats_counts_occupied_opening_minutes_once(client, seeded, student_headers, admin_headers, day):
    occupied_id = seeded["B-204"]
    free_id = seeded["B-205"]
    assert _book(client, student_headers, occupied_id, day).status_code == 201
    booking = _book(client, student_headers, free_id, day)
    assert booking.status_code == 201
    assert client.delete(f"{BOOKINGS}/{booking.get_json()['id']}", headers=student_headers).status_code == 200
    assert client.delete(f"/api/v1/rooms/{seeded['A-101']}", headers=admin_headers).status_code == 200

    db.session.add_all([
        _activity(day, "07:30", "08:30", room_id=occupied_id, status="published"),
        _activity(day, "11:00", "13:00", room_id=occupied_id, status="published"),
        _activity(day, "19:30", "21:00", room_id=occupied_id, status="published"),
        _activity(day, "10:00", "12:00", room_id=free_id, status="draft"),
    ])
    db.session.commit()

    response = client.get(STATS, headers=admin_headers, query_string={"date": day.isoformat()})
    assert response.status_code == 200
    assert response.get_json() == {
        "date": day.isoformat(),
        "start": f"{day}T08:00",
        "end": f"{day}T20:00",
        "opening_minutes": 720,
        "count": 2,
        "rooms": [
            {
                "room_id": occupied_id, "room_code": "B-204",
                "busy_minutes": 240, "free_minutes": 480, "utilization_percent": 33.33,
            },
            {
                "room_id": free_id, "room_code": "B-205",
                "busy_minutes": 0, "free_minutes": 720, "utilization_percent": 0.0,
            },
        ],
    }


def test_operations_query_validation(client, admin_headers):
    for path in (NOTIFICATIONS, AUDIT_LOG):
        response = client.get(f"{path}?limit=0&offset=-1", headers=admin_headers)
        assert response.status_code == 400
        assert set(response.get_json()["details"]) == {"limit", "offset"}
    assert client.get(f"{STATS}?date=invalid", headers=admin_headers).status_code == 400
    assert client.get(STATS, headers=admin_headers).get_json()["date"] == date.today().isoformat()

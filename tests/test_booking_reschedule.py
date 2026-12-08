"""PATCH /api/v1/bookings/<id>: moving a booking to another time or room.

Rooms from the `seeded` fixture:
    A-101  lecture_hall  120 seats  projector
    B-204  lab            30 seats  computers, projector
    B-205  lab            25 seats  whiteboard
"""
from datetime import datetime, timedelta

from app.extensions import db
from app.models import Activity, Booking

BOOKINGS = "/api/v1/bookings"
NOTIFICATIONS = "/api/v1/notifications/me"
AUDIT_LOG = "/api/v1/admin/audit-log"
DAY = "2030-12-02"  # always in the future


def _at(hour_minute):
    return f"{DAY}T{hour_minute}"


def _book(client, headers, room_id, start="10:00", end="12:00", attendees=20):
    response = client.post(BOOKINGS, headers=headers, json={
        "room_id": room_id, "title": "Robotics club", "attendees": attendees,
        "start": _at(start), "end": _at(end),
    })
    assert response.status_code == 201
    return response.get_json()["id"]


def _change(client, headers, booking_id, **body):
    return client.patch(f"{BOOKINGS}/{booking_id}", json=body, headers=headers)


def test_move_to_another_time(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    response = _change(client, student_headers, booking_id, start=_at("14:00"), end=_at("16:00"))
    assert response.status_code == 200
    body = response.get_json()
    assert (body["start"], body["end"], body["status"]) == (_at("14:00"), _at("16:00"), "confirmed")
    assert body["id"] == booking_id


def test_the_old_slot_becomes_free_and_the_new_one_is_taken(
    client, seeded, student_headers, other_student_headers
):
    booking_id = _book(client, student_headers, seeded["B-204"])
    _change(client, student_headers, booking_id, start=_at("14:00"), end=_at("16:00"))

    assert _book(client, other_student_headers, seeded["B-204"], "10:00", "12:00")
    clash = client.post(BOOKINGS, headers=other_student_headers, json={
        "room_id": seeded["B-204"], "title": "Chess club", "attendees": 5,
        "start": _at("15:00"), "end": _at("16:00"),
    })
    assert clash.status_code == 409


def test_a_booking_does_not_clash_with_its_own_old_slot(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"], "10:00", "12:00")
    # Extending by an hour overlaps the old 10:00-12:00 slot, which belongs to this booking.
    response = _change(client, student_headers, booking_id, end=_at("13:00"))
    assert response.status_code == 200
    assert response.get_json()["end"] == _at("13:00")


def test_move_to_another_room(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    response = _change(client, student_headers, booking_id, room_id=seeded["A-101"])
    assert response.status_code == 200
    assert response.get_json()["room_code"] == "A-101"


def test_change_only_the_title_and_attendees(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    response = _change(client, student_headers, booking_id, title="Robotics finals", attendees=25)
    assert response.status_code == 200
    body = response.get_json()
    assert (body["title"], body["attendees"], body["start"]) == ("Robotics finals", 25, _at("10:00"))


def test_cannot_move_onto_someone_elses_booking(client, seeded, student_headers, other_student_headers):
    _book(client, other_student_headers, seeded["B-204"], "14:00", "16:00")
    booking_id = _book(client, student_headers, seeded["B-204"], "10:00", "12:00")

    response = _change(client, student_headers, booking_id, start=_at("15:00"), end=_at("17:00"))
    assert response.status_code == 409
    # A refused change leaves the booking where it was.
    assert db.session.get(Booking, booking_id).start_time == datetime.fromisoformat(_at("10:00"))


def test_cannot_move_onto_a_published_lecture(client, seeded, student_headers):
    db.session.add(Activity(
        title="Software Engineering", expected_attendance=40, room_id=seeded["A-101"], status="published",
        start_time=datetime.fromisoformat(_at("14:00")), end_time=datetime.fromisoformat(_at("16:00")),
    ))
    db.session.commit()
    booking_id = _book(client, student_headers, seeded["A-101"], "10:00", "12:00")

    response = _change(client, student_headers, booking_id, start=_at("14:00"), end=_at("15:00"))
    assert response.status_code == 409


def test_the_new_version_passes_the_same_checks_as_a_new_booking(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    cases = [
        ({"attendees": 200}, "attendees"),                                  # B-204 has 30 seats
        ({"room_id": seeded["B-205"], "equipment": ["projector"]}, "equipment"),  # B-205 has none
        ({"start": _at("19:00"), "end": _at("21:00")}, "start"),             # after closing time
        ({"start": "2020-01-01T10:00", "end": "2020-01-01T12:00"}, "start"),  # in the past
        ({"end": _at("09:00")}, "end"),                                     # end before start
    ]
    for body, field in cases:
        response = _change(client, student_headers, booking_id, **body)
        assert response.status_code == 400, body
        assert field in response.get_json()["details"], body


def test_unknown_room_is_404(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    assert _change(client, student_headers, booking_id, room_id=9999).status_code == 404


def test_cannot_change_someone_elses_booking(client, seeded, student_headers, other_student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    response = _change(client, other_student_headers, booking_id, title="Mine now")
    # The same 404 as a booking that does not exist, so ids cannot be probed.
    assert response.status_code == 404
    assert _change(client, other_student_headers, 9999, title="x").status_code == 404


def test_admin_can_change_any_booking(client, seeded, student_headers, admin_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    assert _change(client, admin_headers, booking_id, start=_at("14:00"), end=_at("16:00")).status_code == 200


def test_owner_and_status_cannot_be_changed(client, seeded, student_headers, admin_user):
    booking_id = _book(client, student_headers, seeded["B-204"])
    response = _change(client, student_headers, booking_id, user_id=admin_user.id, status="cancelled")
    assert response.status_code == 400
    assert "user_id" in response.get_json()["details"]["unknown_fields"]


def test_empty_change_is_refused(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    response = client.patch(f"{BOOKINGS}/{booking_id}", json={}, headers=student_headers)
    assert response.status_code == 400


def test_needs_login(client):
    assert client.patch(f"{BOOKINGS}/1", json={"title": "x"}).status_code == 401


def test_cancelled_booking_cannot_be_changed(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    client.delete(f"{BOOKINGS}/{booking_id}", headers=student_headers)
    assert _change(client, student_headers, booking_id, title="Back again").status_code == 409


def test_started_booking_cannot_be_changed(client, seeded, student_user, student_headers):
    started = datetime.now() - timedelta(minutes=30)
    booking = Booking(
        user_id=student_user.id, room_id=seeded["B-204"], title="Running now", attendees=5,
        start_time=started, end_time=started + timedelta(hours=2), status="confirmed",
    )
    db.session.add(booking)
    db.session.commit()
    assert _change(client, student_headers, booking.id, title="Too late").status_code == 409


def test_change_reaches_the_owner_and_the_audit_log(
    client, seeded, student_user, student_headers, admin_user, admin_headers
):
    booking_id = _book(client, student_headers, seeded["B-204"])
    _change(client, admin_headers, booking_id, start=_at("14:00"), end=_at("16:00"))

    latest = client.get(NOTIFICATIONS, headers=student_headers).get_json()["notifications"][0]
    assert latest["event_type"] == "BookingRescheduled"
    assert latest["booking_id"] == booking_id

    record = client.get(AUDIT_LOG, headers=admin_headers).get_json()["records"][0]
    assert record["event_type"] == "BookingRescheduled"
    assert record["actor_user_id"] == admin_user.id
    assert record["details"]["booking"]["user_id"] == student_user.id

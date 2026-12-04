"""Confirmed bookings appear as busy time in /availability (BookingBusySource)."""
from datetime import datetime

from app.availability.service import get_availability_service
from app.bookings.busy_source import BookingBusySource

DAY = "2030-12-02"
BOOKING_TITLE = "Secret surprise party"


def _book(client, headers, room_id, start="10:00", end="12:00"):
    body = {
        "room_id": room_id,
        "title": BOOKING_TITLE,
        "start": f"{DAY}T{start}",
        "end": f"{DAY}T{end}",
        "attendees": 10,
    }
    response = client.post("/api/v1/bookings", json=body, headers=headers)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["id"]


def _at(hour):
    return datetime.fromisoformat(f"{DAY}T{hour:02d}:00")


def _free_room_codes(client, start, end):
    response = client.get(f"/api/v1/availability?start={DAY}T{start}&end={DAY}T{end}")
    return {room["code"] for room in response.get_json()["free_rooms"]}


def test_booked_room_is_busy_in_the_day_view(client, seeded, student_headers):
    _book(client, student_headers, seeded["B-204"])
    day = client.get(f"/api/v1/rooms/{seeded['B-204']}/availability?date={DAY}").get_json()
    assert day["busy"] == [{"start": f"{DAY}T10:00", "end": f"{DAY}T12:00", "kind": "booking", "title": ""}]
    assert day["free"] == [
        {"start": f"{DAY}T08:00", "end": f"{DAY}T10:00"},
        {"start": f"{DAY}T12:00", "end": f"{DAY}T20:00"},
    ]


def test_booked_room_is_not_listed_as_free(client, seeded, student_headers):
    _book(client, student_headers, seeded["B-204"])
    assert "B-204" not in _free_room_codes(client, "11:00", "13:00")
    # Other rooms and the time right after the booking stay free.
    assert "B-205" in _free_room_codes(client, "11:00", "13:00")
    assert "B-204" in _free_room_codes(client, "12:00", "13:00")


def test_cancelled_booking_frees_the_room_again(client, seeded, student_headers):
    booking_id = _book(client, student_headers, seeded["B-204"])
    client.delete(f"/api/v1/bookings/{booking_id}", headers=student_headers)
    assert "B-204" in _free_room_codes(client, "10:00", "12:00")


def test_public_availability_hides_who_booked_and_why(client, seeded, student_user, student_headers):
    _book(client, student_headers, seeded["B-204"])
    raw = client.get(f"/api/v1/availability?date={DAY}").get_data(as_text=True)
    assert BOOKING_TITLE not in raw
    assert student_user.email not in raw


def test_is_free_sees_bookings(app, seeded, student_headers, client):
    _book(client, student_headers, seeded["B-204"])
    service = get_availability_service()
    assert not service.is_free(seeded["B-204"], _at(11), _at(12))
    assert service.is_free(seeded["B-204"], _at(12), _at(13))


def test_source_returns_only_the_rooms_and_window_asked_for(client, seeded, student_headers, other_student_headers):
    _book(client, student_headers, seeded["B-204"], "10:00", "12:00")
    _book(client, other_student_headers, seeded["B-205"], "14:00", "15:00")
    source = BookingBusySource()

    slots = source.busy_slots([seeded["B-204"], seeded["B-205"]], _at(8), _at(20))
    assert [(slot.room_id, slot.start.hour) for slot in slots] == [(seeded["B-204"], 10), (seeded["B-205"], 14)]
    assert source.busy_slots([seeded["B-205"]], _at(8), _at(12)) == []
    assert source.busy_slots([], _at(8), _at(20)) == []

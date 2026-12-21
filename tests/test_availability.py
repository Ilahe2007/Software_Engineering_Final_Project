from datetime import datetime

import pytest

from app.availability.service import get_availability_service
from app.availability.slots import BusySlot, free_ranges, merge_ranges
from app.availability.sources import StaticBusySource, register_busy_source


def at(hour, minute=0, day=1):
    return datetime(2026, 12, day, hour, minute)


class TestSlotHelpers:
    def test_merge_overlapping_and_touching(self):
        ranges = [(at(13), at(14)), (at(9), at(11)), (at(10), at(12)), (at(12), at(12, 30))]
        assert merge_ranges(ranges) == [(at(9), at(12, 30)), (at(13), at(14))]

    def test_free_ranges_in_window(self):
        busy = [(at(7), at(9)), (at(12), at(13)), (at(19), at(22))]
        assert free_ranges(busy, at(8), at(20)) == [(at(9), at(12)), (at(13), at(19))]

    def test_whole_day_free(self):
        assert free_ranges([], at(8), at(20)) == [(at(8), at(20))]

    def test_back_to_back_slots_do_not_overlap(self):
        slot = BusySlot(1, at(10), at(12), "lecture")
        assert not slot.overlaps(at(12), at(13))
        assert slot.overlaps(at(11, 59), at(13))


@pytest.fixture
def busy(app, seeded):
    """Lab B-204 has a lecture 10-12; lecture hall A-101 has an exam 14-16."""
    source = StaticBusySource([
        BusySlot(seeded["B-204"], at(10), at(12), "lecture", "Databases"),
        BusySlot(seeded["A-101"], at(14), at(16), "exam", "Algorithms final"),
    ])
    register_busy_source(app, source)
    return source


def test_day_view(client, busy, seeded):
    response = client.get("/api/v1/availability?date=2026-12-01&building=B")
    assert response.status_code == 200
    rooms = {entry["room"]["code"]: entry for entry in response.get_json()["rooms"]}

    assert rooms["B-204"]["busy"] == [
        {"start": "2026-12-01T10:00", "end": "2026-12-01T12:00", "kind": "lecture", "title": "Databases"}
    ]
    assert rooms["B-204"]["free"] == [
        {"start": "2026-12-01T08:00", "end": "2026-12-01T10:00"},
        {"start": "2026-12-01T12:00", "end": "2026-12-01T20:00"},
    ]
    assert rooms["B-205"]["free"] == [{"start": "2026-12-01T08:00", "end": "2026-12-01T20:00"}]


def test_free_rooms_for_a_window(client, busy):
    response = client.get("/api/v1/availability?start=2026-12-01T11:00&end=2026-12-01T15:00")
    free = [room["code"] for room in response.get_json()["free_rooms"]]
    assert free == ["B-205"]


def test_free_rooms_with_filters(client, busy):
    url = "/api/v1/availability?start=2026-12-01T12:00&end=2026-12-01T13:00&equipment=computers"
    assert [r["code"] for r in client.get(url).get_json()["free_rooms"]] == ["B-204"]


def test_any_requirement_keeps_time_window_mandatory(client, busy):
    url = "/api/v1/availability?match=or&room_type=lab&building=A"
    day = client.get(url + "&date=2026-12-01").json
    assert len(day["rooms"]) == 3
    window = client.get(url + "&start=2026-12-01T11:00&end=2026-12-01T15:00").json
    assert [room["code"] for room in window["free_rooms"]] == ["B-205"]


def test_window_outside_opening_hours(client, busy):
    response = client.get("/api/v1/availability?start=2026-12-01T19:00&end=2026-12-01T21:00")
    assert response.status_code == 400


def test_time_with_timezone_is_refused(client, busy):
    response = client.get("/api/v1/availability?start=2026-12-01T10:00Z&end=2026-12-01T12:00Z")
    assert response.status_code == 400
    assert "start" in response.get_json()["details"]

    response = client.get("/api/v1/availability?start=2026-12-01T10:00%2B04:00&end=2026-12-01T12:00%2B04:00")
    assert response.status_code == 400


def test_bad_or_missing_parameters(client, busy):
    assert client.get("/api/v1/availability").status_code == 400
    assert client.get("/api/v1/availability?date=tomorrow").status_code == 400
    assert client.get("/api/v1/availability?start=2026-12-01T10:00").status_code == 400


def test_one_room_day(client, busy, seeded):
    response = client.get(f"/api/v1/rooms/{seeded['A-101']}/availability?date=2026-12-01")
    assert response.status_code == 200
    assert response.get_json()["busy"][0]["kind"] == "exam"


def test_is_free_for_part_b(app, busy, seeded):
    service = get_availability_service()
    assert service.is_free(seeded["B-204"], at(12), at(13)) is True
    assert service.is_free(seeded["B-204"], at(11), at(13)) is False
    assert service.is_free(seeded["B-204"], at(6), at(7)) is False  # before opening
    assert service.is_free(9999, at(12), at(13)) is False

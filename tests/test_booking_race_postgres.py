"""Two people book the same room at the same moment, on a real PostgreSQL.

SQLite ignores SELECT ... FOR UPDATE, so the other booking tests can only check the
order of the steps. These tests need PostgreSQL and run only when TEST_POSTGRES_URL
is set (CI starts a PostgreSQL service for them):

    export TEST_POSTGRES_URL=postgresql://postgres:postgres@localhost:5432/booking_tests
    pytest tests/test_booking_race_postgres.py

The tables in that database are dropped and created again.
"""
import os
import threading
import time

import pytest

from app import create_app
from app.auth.tokens import create_access_token
from app.config import TestingConfig, _database_url
from app.extensions import db
from app.models import Booking, Room, RoomType, User
from app.repositories import BookingRepository

POSTGRES_URL = os.environ.get("TEST_POSTGRES_URL")
pytestmark = pytest.mark.skipif(not POSTGRES_URL, reason="needs PostgreSQL: set TEST_POSTGRES_URL")

BODY = {
    "room_id": None, "title": "Robotics club", "attendees": 10,
    "start": "2030-12-02T10:00", "end": "2030-12-02T12:00",
}
# Long enough that the second request surely reaches the room lock while the first holds it.
HOLD_SECONDS = 0.5


@pytest.fixture
def pg_app(monkeypatch):
    monkeypatch.setattr(TestingConfig, "SQLALCHEMY_DATABASE_URI", _database_url(POSTGRES_URL))
    app = create_app("testing")
    with app.app_context():
        db.drop_all()
        db.create_all()
        room = Room(code="B-204", building="B", capacity=30, room_type=RoomType(name="lab"))
        users = [
            User(email=f"student{n}@ufaz.az", full_name=f"Student {n}", password_hash="unused", role="student")
            for n in (1, 2)
        ]
        db.session.add_all([room, *users])
        db.session.commit()
        secret, minutes = app.config["SECRET_KEY"], app.config["JWT_ACCESS_MINUTES"]
        app.race = {
            "room_id": room.id,
            "headers": [{"Authorization": f"Bearer {create_access_token(u, secret, minutes)}"} for u in users],
        }
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def _post(app, headers, results, index):
    response = app.test_client().post("/api/v1/bookings", json={**BODY, "room_id": app.race["room_id"]},
                                      headers=headers)
    results[index] = response.status_code


def _confirmed_bookings(app):
    with app.app_context():
        return db.session.scalar(
            db.select(db.func.count()).select_from(Booking).where(Booking.status == "confirmed")
        )


def test_only_one_of_two_simultaneous_bookings_is_confirmed(pg_app, monkeypatch):
    """The first request holds the room lock; the second waits for it, then sees the clash."""
    lock_room, add = BookingRepository.lock_room, BookingRepository.add
    first_has_lock = threading.Event()
    lock_times, commit_times = [], []

    def lock_and_hold(self, room_id):
        room = lock_room(self, room_id)
        lock_times.append(time.monotonic())
        if not first_has_lock.is_set():
            first_has_lock.set()
            time.sleep(HOLD_SECONDS)  # keep the lock while the other request arrives
        return room

    def add_and_note_commit(self, booking):
        saved = add(self, booking)  # commits, which releases the room lock
        commit_times.append(time.monotonic())
        return saved

    monkeypatch.setattr(BookingRepository, "lock_room", lock_and_hold)
    monkeypatch.setattr(BookingRepository, "add", add_and_note_commit)
    results = [None, None]
    first = threading.Thread(target=_post, args=(pg_app, pg_app.race["headers"][0], results, 0))
    second = threading.Thread(target=_post, args=(pg_app, pg_app.race["headers"][1], results, 1))
    first.start()
    assert first_has_lock.wait(timeout=10)
    second.start()
    first.join(timeout=30)
    second.join(timeout=30)

    assert sorted(results) == [201, 409]
    assert _confirmed_bookings(pg_app) == 1
    # The second request got the room lock only after the first booking was committed.
    assert len(lock_times) == 2 and len(commit_times) == 1
    assert lock_times[1] >= commit_times[0]


def test_without_the_room_lock_both_bookings_get_through(pg_app, monkeypatch):
    """Control: the same race without FOR UPDATE double-books the room.

    This shows the test above can really see a race, so its pass is not luck.
    """
    both_checked_the_room = threading.Barrier(2, timeout=10)

    def get_without_lock(self, room_id):
        room = db.session.get(Room, room_id)
        both_checked_the_room.wait()  # both requests pass this point before either saves
        return room

    monkeypatch.setattr(BookingRepository, "lock_room", get_without_lock)
    results = [None, None]
    threads = [
        threading.Thread(target=_post, args=(pg_app, pg_app.race["headers"][i], results, i)) for i in (0, 1)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert results == [201, 201]
    assert _confirmed_bookings(pg_app) == 2

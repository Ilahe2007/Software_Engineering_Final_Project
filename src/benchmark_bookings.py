"""Measure booking validation and persistence: POST /api/v1/bookings end to end.

Each timed request goes through the whole server path: token check, request
validation, room lock, the chain of checks, the availability Facade, the insert
and commit, and the event listeners (notification and audit log). Building the
dataset and logging in are outside the timed interval.

    python -B src/benchmark_bookings.py --seed 42 --requests 50
    python -B src/benchmark_bookings.py --database-url postgresql://user:pass@localhost/db
"""

import argparse
import logging
from datetime import date, datetime, time, timedelta
from random import Random
from statistics import median, quantiles
from time import perf_counter

from app import create_app
from app.auth.tokens import create_access_token
from app.config import CONFIGS, TestingConfig, _database_url
from app.extensions import db
from app.models import Booking, Equipment, Room, RoomType, User

# (rooms, bookings already in the database)
CASES = ((10, 200), (30, 1000), (50, 3000))
TARGET_SECONDS = 0.5
DAYS = 60
FIRST_DAY = date(2031, 1, 6)  # a Monday, far enough ahead to always be in the future
OPENING_HOUR, CLOSING_HOUR = 8, 20


def _random_slot(rng):
    day = FIRST_DAY + timedelta(days=rng.randrange(DAYS))
    start_hour = rng.randrange(OPENING_HOUR, CLOSING_HOUR - 2)
    start = datetime.combine(day, time(start_hour, rng.choice((0, 30))))
    return start, start + timedelta(minutes=rng.choice((60, 90, 120)))


def build_dataset(room_count, booking_count, seed):
    """Rooms and existing bookings as plain tuples, so the same seed gives the same data."""
    rng = Random(seed)
    rooms = [
        (f"R-{number:03d}", rng.choice((20, 30, 60, 120)), "lab" if number % 4 == 0 else "lecture_hall")
        for number in range(1, room_count + 1)
    ]
    bookings = []
    for _ in range(booking_count):
        start, end = _random_slot(rng)
        bookings.append((rng.randrange(room_count), start, end))
    return rooms, bookings


def _make_app(database_url):
    if database_url is None:
        app = create_app("testing")
    else:
        url = _database_url(database_url)
        CONFIGS["benchmark"] = type("BenchmarkConfig", (TestingConfig,), {"SQLALCHEMY_DATABASE_URI": url})
        try:
            app = create_app("benchmark")
        finally:
            del CONFIGS["benchmark"]
    # One log line per request would flood the table; warnings and errors still show.
    app.logger.setLevel(logging.WARNING)
    app.logger.getChild("requests").setLevel(logging.WARNING)
    return app


def _load(app, rooms, bookings):
    with app.app_context():
        db.drop_all()
        db.create_all()
        types = {name: RoomType(name=name) for name in ("lab", "lecture_hall")}
        projector = Equipment(name="projector")
        room_rows = [
            Room(code=code, building=code[0], capacity=capacity, room_type=types[kind], equipment=[projector])
            for code, capacity, kind in rooms
        ]
        user = User(email="bench@ufaz.az", full_name="Benchmark User", password_hash="unused", role="student")
        db.session.add_all([*room_rows, user])
        db.session.flush()
        # Existing bookings bypass the API: they may overlap each other, which only makes
        # the overlap check work harder.
        db.session.add_all(
            Booking(user_id=user.id, room_id=room_rows[index].id, title="Existing event", attendees=10,
                    start_time=start, end_time=end, status="confirmed")
            for index, start, end in bookings
        )
        db.session.commit()
        token = create_access_token(user, app.config["SECRET_KEY"], app.config["JWT_ACCESS_MINUTES"])
        return [room.id for room in room_rows], token


def run_case(room_count, booking_count, seed, requests, database_url=None):
    """Returns (durations in seconds, confirmed count, rejected count)."""
    rooms, bookings = build_dataset(room_count, booking_count, seed)
    app = _make_app(database_url)
    room_ids, token = _load(app, rooms, bookings)
    client = app.test_client()
    headers = {"Authorization": f"Bearer {token}"}
    rng = Random(seed + 1)
    durations, confirmed, rejected = [], 0, 0
    try:
        for _ in range(requests):
            start, end = _random_slot(rng)
            body = {
                "room_id": rng.choice(room_ids), "title": "Benchmark event", "attendees": 10,
                "start": start.isoformat(timespec="minutes"), "end": end.isoformat(timespec="minutes"),
            }
            began = perf_counter()
            response = client.post("/api/v1/bookings", json=body, headers=headers)
            durations.append(perf_counter() - began)
            if response.status_code == 201:
                confirmed += 1
            elif response.status_code == 409:
                rejected += 1
            else:
                raise RuntimeError(f"unexpected status {response.status_code}: {response.get_json()}")
    finally:
        with app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
    return durations, confirmed, rejected


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=42, help="dataset seed (default: 42)")
    parser.add_argument("--requests", type=int, default=50, help="timed booking requests per case (default: 50)")
    parser.add_argument(
        "--database-url",
        help="run against this database instead of in-memory SQLite. ALL ITS TABLES ARE DROPPED.",
    )
    args = parser.parse_args(argv)
    if args.requests < 1:
        parser.error("--requests must be at least 1")

    database = "in-memory SQLite" if args.database_url is None else args.database_url.split("://", 1)[0]
    print(
        f"POST /api/v1/bookings | {database} | seed={args.seed} | requests per case={args.requests} "
        f"| target < {TARGET_SECONDS * 1000:.0f} ms"
    )
    print("Rooms  Existing  Confirmed  Rejected  Median (ms)  P95 (ms)  Max (ms)  Target")
    for room_count, booking_count in CASES:
        durations, confirmed, rejected = run_case(
            room_count, booking_count, args.seed, args.requests, args.database_url
        )
        slowest = max(durations)
        p95 = quantiles(durations, n=20)[-1] if len(durations) > 1 else slowest
        target = "met" if slowest < TARGET_SECONDS else "missed"
        print(
            f"{room_count:>5}  {booking_count:>8}  {confirmed:>9}  {rejected:>8}  "
            f"{median(durations) * 1000:>11.2f}  {p95 * 1000:>8.2f}  {slowest * 1000:>8.2f}  {target}"
        )


if __name__ == "__main__":
    main()

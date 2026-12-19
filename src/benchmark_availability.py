"""Measure the room availability query: GET /api/v1/availability end to end.

Each timed request goes through the whole server path: query parsing and
validation, the room filters, the availability Facade combining published
academic activities and confirmed bookings, slot computation inside opening
hours, and JSON serialisation. Building the dataset is outside the timed
interval. Both forms of the endpoint are timed: the day view (``?date=``) and the
free-rooms window (``?start=&end=``).

    python -B src/benchmark_availability.py --seed 42 --requests 50
    python -B src/benchmark_availability.py --database-url postgresql://user:pass@localhost/db
"""

import argparse
import logging
from datetime import date, datetime, time, timedelta
from random import Random
from statistics import median, quantiles
from time import perf_counter

from app import create_app
from app.config import CONFIGS, TestingConfig, _database_url
from app.extensions import db
from app.models import Activity, Booking, Equipment, Room, RoomType, User

# (rooms, published activities, confirmed bookings already in the database)
CASES = ((10, 300, 200), (30, 1500, 1000), (50, 4000, 3000))
TARGET_SECONDS = 0.3
DAYS = 60
FIRST_DAY = date(2031, 1, 6)  # a Monday, far enough ahead to always be in the future
OPENING_HOUR, CLOSING_HOUR = 8, 20


def _random_slot(rng):
    day = FIRST_DAY + timedelta(days=rng.randrange(DAYS))
    start_hour = rng.randrange(OPENING_HOUR, CLOSING_HOUR - 2)
    start = datetime.combine(day, time(start_hour, rng.choice((0, 30))))
    return start, start + timedelta(minutes=rng.choice((60, 90, 120)))


def build_dataset(room_count, activity_count, booking_count, seed):
    """Rooms, published activities and bookings as plain tuples, so the same seed gives the same data."""
    rng = Random(seed)
    rooms = [
        (f"R-{number:03d}", rng.choice((20, 30, 60, 120)), "lab" if number % 4 == 0 else "lecture_hall")
        for number in range(1, room_count + 1)
    ]
    activities = []
    for _ in range(activity_count):
        start, end = _random_slot(rng)
        activities.append((rng.randrange(room_count), start, end))
    bookings = []
    for _ in range(booking_count):
        start, end = _random_slot(rng)
        bookings.append((rng.randrange(room_count), start, end))
    return rooms, activities, bookings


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


def _load(app, rooms, activities, bookings):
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
        # Rows bypass the API and may overlap each other: availability must still merge them correctly.
        db.session.add_all(
            Activity(external_id=f"ACT-{number}", title="Lecture", kind="lecture", expected_attendance=20,
                     start_time=start, end_time=end, room_id=room_rows[index].id, status="published",
                     source="benchmark")
            for number, (index, start, end) in enumerate(activities)
        )
        db.session.add_all(
            Booking(user_id=user.id, room_id=room_rows[index].id, title="Existing event", attendees=10,
                    start_time=start, end_time=end, status="confirmed")
            for index, start, end in bookings
        )
        db.session.commit()


def run_case(room_count, activity_count, booking_count, seed, requests, database_url=None):
    """Returns (day-view durations, window durations) in seconds."""
    rooms, activities, bookings = build_dataset(room_count, activity_count, booking_count, seed)
    app = _make_app(database_url)
    _load(app, rooms, activities, bookings)
    client = app.test_client()
    rng = Random(seed + 1)
    day_durations, window_durations = [], []
    try:
        for _ in range(requests):
            start, end = _random_slot(rng)
            day_query = {"date": start.date().isoformat()}
            window_query = {"start": start.isoformat(timespec="minutes"), "end": end.isoformat(timespec="minutes")}
            for query, durations in ((day_query, day_durations), (window_query, window_durations)):
                began = perf_counter()
                response = client.get("/api/v1/availability", query_string=query)
                durations.append(perf_counter() - began)
                if response.status_code != 200:
                    raise RuntimeError(f"unexpected status {response.status_code}: {response.get_json()}")
    finally:
        with app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
    return day_durations, window_durations


def _summary(durations):
    slowest = max(durations)
    p95 = quantiles(durations, n=20)[-1] if len(durations) > 1 else slowest
    return median(durations) * 1000, p95 * 1000, slowest * 1000, "met" if slowest < TARGET_SECONDS else "missed"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=42, help="dataset seed (default: 42)")
    parser.add_argument("--requests", type=int, default=50, help="timed requests per form per case (default: 50)")
    parser.add_argument(
        "--database-url",
        help="run against this database instead of in-memory SQLite. ALL ITS TABLES ARE DROPPED.",
    )
    args = parser.parse_args(argv)
    if args.requests < 1:
        parser.error("--requests must be at least 1")

    database = "in-memory SQLite" if args.database_url is None else args.database_url.split("://", 1)[0]
    print(
        f"GET /api/v1/availability | {database} | seed={args.seed} | requests per form={args.requests} "
        f"| target < {TARGET_SECONDS * 1000:.0f} ms"
    )
    print("Rooms  Activities  Bookings  Form    Median (ms)  P95 (ms)  Max (ms)  Target")
    for room_count, activity_count, booking_count in CASES:
        day_durations, window_durations = run_case(
            room_count, activity_count, booking_count, args.seed, args.requests, args.database_url
        )
        for form, durations in (("day", day_durations), ("window", window_durations)):
            med, p95, slowest, target = _summary(durations)
            print(
                f"{room_count:>5}  {activity_count:>10}  {booking_count:>8}  {form:<6}  "
                f"{med:>11.2f}  {p95:>8.2f}  {slowest:>8.2f}  {target}"
            )


if __name__ == "__main__":
    main()

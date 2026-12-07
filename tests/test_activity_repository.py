from datetime import datetime

import pytest

from app.extensions import db
from app.models import Activity, Equipment, Room
from app.repositories import ActivityRepository


def _make_activity(**overrides):
    defaults = {
        "title": "Software Engineering Lecture",
        "kind": "lecture",
        "course_code": "UE606",
        "instructor": "Prof. Paretta",
        "expected_attendance": 45,
        "start_time": datetime(2026, 12, 10, 9, 0),
        "end_time": datetime(2026, 12, 10, 11, 0),
        "status": "draft",
        "source": "manual",
    }
    defaults.update(overrides)
    return Activity(**defaults)


def test_add_get_and_get_by_external_id(app):
    repo = ActivityRepository()
    created = repo.add(_make_activity(external_id="EXT-100"))

    assert repo.get(created.id).title == "Software Engineering Lecture"
    assert repo.get(999999) is None
    assert repo.get_by_external_id("EXT-100").id == created.id
    assert repo.get_by_external_id("MISSING") is None
    assert repo.get_by_external_id("") is None
    assert repo.get_by_external_id(None) is None


def test_add_without_commit_can_rollback_or_save(app):
    repo = ActivityRepository()

    temp = repo.add(_make_activity(external_id="TMP-1"), commit=False)
    assert temp.id is not None
    repo.rollback()
    assert repo.get_by_external_id("TMP-1") is None

    saved = repo.add(_make_activity(external_id="SAVED-1"), commit=False)
    repo.save()
    assert repo.get(saved.id) is not None


def test_list_activities_filters_and_ordering(app, seeded):
    repo = ActivityRepository()
    room_id = seeded["B-204"]

    a1 = repo.add(
        _make_activity(
            title="Morning Lecture",
            kind="lecture",
            status="published",
            source="csv",
            course_code="CS301",
            room_id=room_id,
            start_time=datetime(2026, 12, 10, 9, 0),
            end_time=datetime(2026, 12, 10, 11, 0),
        )
    )
    a2 = repo.add(
        _make_activity(
            title="Afternoon Exam",
            kind="exam",
            status="draft",
            source="json",
            course_code="CS401",
            room_id=None,
            start_time=datetime(2026, 12, 10, 14, 0),
            end_time=datetime(2026, 12, 10, 16, 0),
        )
    )

    assert [a.id for a in repo.list_activities()] == [a1.id, a2.id]
    assert [a.id for a in repo.list_activities(kind="EXAM")] == [a2.id]
    assert [a.id for a in repo.list_activities(status="PUBLISHED")] == [a1.id]
    assert [a.id for a in repo.list_activities(source="CSV")] == [a1.id]
    assert [a.id for a in repo.list_activities(course_code="cs301")] == [a1.id]
    assert [a.id for a in repo.list_activities(room_id=room_id)] == [a1.id]
    assert [a.id for a in repo.list_activities(unassigned_only=True)] == [a2.id]

    # Half-open [start, end) window: touching at 11:00 does not include a1.
    window = repo.list_activities(
        start=datetime(2026, 12, 10, 11, 0),
        end=datetime(2026, 12, 10, 15, 0),
    )
    assert [a.id for a in window] == [a2.id]


def test_find_in_rooms_and_find_overlapping(app, seeded):
    repo = ActivityRepository()
    rooms = list(db.session.scalars(db.select(Room).order_by(Room.id)))
    assert len(rooms) >= 2
    r1, r2 = rooms[0].id, rooms[1].id

    pub = repo.add(
        _make_activity(
            title="Published Slot",
            room_id=r1,
            status="published",
            start_time=datetime(2026, 12, 11, 10, 0),
            end_time=datetime(2026, 12, 11, 12, 0),
        )
    )
    sched = repo.add(
        _make_activity(
            title="Scheduled Slot",
            room_id=r2,
            status="scheduled",
            start_time=datetime(2026, 12, 11, 11, 0),
            end_time=datetime(2026, 12, 11, 13, 0),
        )
    )
    draft = repo.add(
        _make_activity(
            title="Draft Slot",
            room_id=r1,
            status="draft",
            start_time=datetime(2026, 12, 11, 10, 30),
            end_time=datetime(2026, 12, 11, 11, 30),
        )
    )

    assert repo.find_in_rooms([], datetime(2026, 12, 11, 9, 0), datetime(2026, 12, 11, 14, 0)) == []

    in_rooms = repo.find_in_rooms(
        [r1, r2],
        datetime(2026, 12, 11, 10, 30),
        datetime(2026, 12, 11, 11, 30),
    )
    assert [a.id for a in in_rooms] == [pub.id, sched.id]

    all_statuses = repo.find_in_rooms(
        [r1],
        datetime(2026, 12, 11, 10, 30),
        datetime(2026, 12, 11, 11, 30),
        statuses=None,
    )
    assert [a.id for a in all_statuses] == [pub.id, draft.id]

    # Adjacent slot [12:00, 14:00) does not overlap [10:00, 12:00).
    assert repo.find_overlapping(r1, datetime(2026, 12, 11, 12, 0), datetime(2026, 12, 11, 14, 0)) == []

    overlaps = repo.find_overlapping(r1, datetime(2026, 12, 11, 11, 0), datetime(2026, 12, 11, 12, 30))
    assert [a.id for a in overlaps] == [pub.id]

    excluded = repo.find_overlapping(
        r1,
        datetime(2026, 12, 11, 11, 0),
        datetime(2026, 12, 11, 12, 30),
        exclude_activity_id=pub.id,
    )
    assert excluded == []

    overlaps_any_status = repo.find_overlapping(
        r1,
        datetime(2026, 12, 11, 10, 30),
        datetime(2026, 12, 11, 11, 30),
        statuses=None,
    )
    assert [a.id for a in overlaps_any_status] == [pub.id, draft.id]


def test_upsert_by_external_id_creates_and_updates(app, seeded):
    repo = ActivityRepository()
    projector = db.session.scalar(db.select(Equipment).where(Equipment.name == "projector"))
    computers = db.session.scalar(db.select(Equipment).where(Equipment.name == "computers"))

    payload = {
        "title": "Algorithms Lab",
        "kind": "tutorial",
        "course_code": "CS202",
        "instructor": "Dr. Hasanov",
        "expected_attendance": 25,
        "start_time": datetime(2026, 12, 12, 9, 0),
        "end_time": datetime(2026, 12, 12, 10, 30),
        "source": "csv",
    }
    activity, created = repo.upsert_by_external_id(
        "  CS202-T1  ",
        payload,
        required_equipment=[projector],
    )
    assert created is True
    assert activity.external_id == "CS202-T1"
    assert [e.name for e in activity.required_equipment] == ["projector"]

    updated, created_again = repo.upsert_by_external_id(
        "CS202-T1",
        {"title": "Algorithms Lab (Updated)", "expected_attendance": 30},
        required_equipment=[projector, computers],
    )
    assert created_again is False
    assert updated.id == activity.id
    assert updated.title == "Algorithms Lab (Updated)"
    assert updated.expected_attendance == 30
    assert [e.name for e in updated.required_equipment] == ["computers", "projector"]


def test_upsert_validation_and_uncommitted_transaction(app):
    repo = ActivityRepository()

    with pytest.raises(ValueError, match="non-empty string"):
        repo.upsert_by_external_id("   ", {"title": "Bad"})

    with pytest.raises(ValueError, match="Unsupported Activity field"):
        repo.upsert_by_external_id("EXT-BAD", {"id": 1, "unknown": "x"})

    _, created = repo.upsert_by_external_id(
        "EXT-BATCH",
        {
            "title": "Batch Item",
            "expected_attendance": 20,
            "start_time": datetime(2026, 12, 13, 9, 0),
            "end_time": datetime(2026, 12, 13, 10, 0),
        },
        commit=False,
    )
    assert created is True
    repo.rollback()
    assert repo.get_by_external_id("EXT-BATCH") is None


def test_delete_delete_by_source_and_count(app, seeded):
    repo = ActivityRepository()
    projector = db.session.scalar(db.select(Equipment).where(Equipment.name == "projector"))

    a1 = _make_activity(title="CSV 1", source="csv", status="draft")
    a1.required_equipment = [projector]
    repo.add(a1)
    a2 = repo.add(_make_activity(title="CSV 2", source="csv", status="published"))
    a3 = repo.add(_make_activity(title="JSON 1", source="json", status="published"))

    assert repo.count() == 3
    assert repo.count(status="PUBLISHED") == 2
    assert repo.count(source="CSV") == 2
    assert repo.count(status="published", source="csv") == 1

    repo.delete(a2, commit=False)
    repo.save()
    assert repo.get(a2.id) is None
    assert repo.count() == 2

    removed_uncommitted = repo.delete_by_source("json", commit=False)
    assert removed_uncommitted == 1
    repo.rollback()
    assert repo.get(a3.id) is not None

    removed = repo.delete_by_source("CSV")
    assert removed == 1
    assert repo.count() == 1

    repo.delete(a3)
    assert repo.count() == 0

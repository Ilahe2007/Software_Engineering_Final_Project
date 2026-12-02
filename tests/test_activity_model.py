from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import ACTIVITY_KINDS, ACTIVITY_STATUSES, Activity, Equipment, Room, RoomType


def _make_activity(**overrides):
    defaults = {
        "title": "Software Engineering Lecture",
        "expected_attendance": 45,
        "start_time": datetime(2026, 12, 10, 9, 0),
        "end_time": datetime(2026, 12, 10, 11, 0),
    }
    defaults.update(overrides)
    return Activity(**defaults)


def test_create_activity_with_defaults(app):
    activity = _make_activity()
    db.session.add(activity)
    db.session.commit()

    saved = db.session.get(Activity, activity.id)
    assert saved is not None
    assert saved.kind == "lecture"
    assert saved.status == "draft"
    assert saved.source == "manual"
    assert saved.room_id is None
    assert saved.external_id is None
    assert saved.created_at is not None
    assert saved.updated_at is not None


def test_activity_to_dict_with_relationships(app, seeded):
    room = db.session.get(Room, seeded["B-204"])
    lab_type = db.session.scalar(db.select(RoomType).where(RoomType.name == "lab"))
    projector = db.session.scalar(db.select(Equipment).where(Equipment.name == "projector"))
    computers = db.session.scalar(db.select(Equipment).where(Equipment.name == "computers"))

    activity = _make_activity(
        external_id="UE606-LAB-01",
        title="Software Engineering Lab",
        kind="tutorial",
        course_code="UE606",
        instructor="Dr. Aliyev",
        expected_attendance=25,
        required_room_type=lab_type,
        required_equipment=[projector, computers],
        room=room,
        status="published",
        source="csv",
    )
    db.session.add(activity)
    db.session.commit()

    payload = activity.to_dict()
    assert payload["id"] == activity.id
    assert payload["external_id"] == "UE606-LAB-01"
    assert payload["title"] == "Software Engineering Lab"
    assert payload["kind"] == "tutorial"
    assert payload["course_code"] == "UE606"
    assert payload["instructor"] == "Dr. Aliyev"
    assert payload["expected_attendance"] == 25
    assert payload["start"] == "2026-12-10T09:00"
    assert payload["end"] == "2026-12-10T11:00"
    assert payload["required_room_type"] == "lab"
    # Equipment is ordered alphabetically by Equipment.name.
    assert payload["required_equipment"] == ["computers", "projector"]
    assert payload["room_id"] == room.id
    assert payload["room_code"] == "B-204"
    assert payload["status"] == "published"
    assert payload["source"] == "csv"
    assert payload["created_at"] is not None
    assert payload["updated_at"] is not None


def test_activity_to_dict_without_optional_relations(app):
    activity = _make_activity()
    db.session.add(activity)
    db.session.commit()

    payload = activity.to_dict()
    assert payload["required_room_type"] is None
    assert payload["required_equipment"] == []
    assert payload["room_id"] is None
    assert payload["room_code"] is None


@pytest.mark.parametrize(
    ("start_time", "end_time"),
    [
        (datetime(2026, 12, 10, 10, 0), datetime(2026, 12, 10, 10, 0)),
        (datetime(2026, 12, 10, 12, 0), datetime(2026, 12, 10, 10, 0)),
    ],
)
def test_activity_rejects_invalid_time_range(app, start_time, end_time):
    db.session.add(_make_activity(start_time=start_time, end_time=end_time))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


@pytest.mark.parametrize("attendance", [0, -10])
def test_activity_rejects_non_positive_attendance(app, attendance):
    db.session.add(_make_activity(expected_attendance=attendance))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_activity_rejects_invalid_kind(app):
    db.session.add(_make_activity(kind="concert"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_activity_rejects_invalid_status(app):
    db.session.add(_make_activity(status="approved"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_activity_external_id_must_be_unique(app):
    db.session.add(_make_activity(external_id="EXT-100"))
    db.session.commit()

    db.session.add(_make_activity(external_id="EXT-100"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_multiple_activities_can_have_null_external_id(app):
    db.session.add_all([_make_activity(title="First"), _make_activity(title="Second")])
    db.session.commit()

    activities = list(db.session.scalars(db.select(Activity)))
    assert len(activities) == 2


def test_activity_accepts_all_defined_kinds_and_statuses(app):
    for index, kind in enumerate(ACTIVITY_KINDS):
        status = ACTIVITY_STATUSES[index % len(ACTIVITY_STATUSES)]
        db.session.add(_make_activity(title=f"Activity {index}", kind=kind, status=status))
    db.session.commit()

    saved = list(db.session.scalars(db.select(Activity)))
    assert len(saved) == len(ACTIVITY_KINDS)

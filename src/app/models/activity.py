"""Academic activities (lectures, tutorials, exams) imported for scheduling."""
from datetime import datetime

from ..extensions import db

ACTIVITY_KINDS = ("lecture", "tutorial", "exam", "meeting")
ACTIVITY_STATUSES = ("draft", "scheduled", "published")

activity_equipment = db.Table(
    "activity_equipment",
    db.Column("activity_id", db.Integer, db.ForeignKey("activities.id", ondelete="CASCADE"), primary_key=True),
    db.Column("equipment_id", db.Integer, db.ForeignKey("equipment.id"), primary_key=True),
)


def _iso(value):
    return value.isoformat(timespec="minutes") if value else None


class Activity(db.Model):
    """An academic event (lecture, tutorial, exam, meeting) that needs a room."""

    __tablename__ = "activities"

    id = db.Column(db.Integer, primary_key=True)
    # Unique identifier from external CSV/JSON university data so re-syncing updates instead of duplicating.
    external_id = db.Column(db.String(64), unique=True, index=True)
    title = db.Column(db.String(150), nullable=False)
    kind = db.Column(db.String(20), nullable=False, default="lecture")
    course_code = db.Column(db.String(32))
    instructor = db.Column(db.String(100))
    expected_attendance = db.Column(db.Integer, nullable=False)
    # Local university time without a timezone. The range includes start and excludes end.
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    required_room_type_id = db.Column(db.Integer, db.ForeignKey("room_types.id"))
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id"))
    status = db.Column(db.String(20), nullable=False, default="draft")
    source = db.Column(db.String(30), nullable=False, default="manual")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    required_room_type = db.relationship("RoomType")
    room = db.relationship("Room")
    required_equipment = db.relationship("Equipment", secondary=activity_equipment, order_by="Equipment.name")

    __table_args__ = (
        db.CheckConstraint("end_time > start_time", name="ck_activities_time_range"),
        db.CheckConstraint("expected_attendance > 0", name="ck_activities_attendance_positive"),
        db.CheckConstraint(f"kind IN {ACTIVITY_KINDS}", name="ck_activities_kind"),
        db.CheckConstraint(f"status IN {ACTIVITY_STATUSES}", name="ck_activities_status"),
        db.Index("ix_activities_room_time", "room_id", "start_time"),
        db.Index("ix_activities_status_time", "status", "start_time"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "external_id": self.external_id,
            "title": self.title,
            "kind": self.kind,
            "course_code": self.course_code,
            "instructor": self.instructor,
            "expected_attendance": self.expected_attendance,
            "start": _iso(self.start_time),
            "end": _iso(self.end_time),
            "required_room_type": self.required_room_type.name if self.required_room_type else None,
            "required_equipment": [item.name for item in self.required_equipment],
            "room_id": self.room_id,
            "room_code": self.room.code if self.room else None,
            "status": self.status,
            "source": self.source,
            "created_at": _iso(self.created_at),
            "updated_at": _iso(self.updated_at),
        }

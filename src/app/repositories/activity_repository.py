"""All database access for academic activities."""
from sqlalchemy import func

from ..extensions import db
from ..models import Activity

UPDATABLE_FIELDS = frozenset(
    {
        "title",
        "kind",
        "course_code",
        "instructor",
        "expected_attendance",
        "start_time",
        "end_time",
        "required_room_type_id",
        "room_id",
        "status",
        "source",
    }
)


class ActivityRepository:
    def get(self, activity_id):
        return db.session.get(Activity, activity_id)

    def get_by_external_id(self, external_id):
        if not external_id:
            return None
        return db.session.scalar(
            db.select(Activity).where(Activity.external_id == external_id)
        )

    def list_activities(
        self,
        *,
        kind=None,
        status=None,
        source=None,
        course_code=None,
        room_id=None,
        unassigned_only=False,
        start=None,
        end=None,
    ):
        """Return activities matching the given filters, ordered by start time."""
        query = db.select(Activity).order_by(Activity.start_time, Activity.id)
        if kind:
            query = query.where(func.lower(Activity.kind) == kind.lower())
        if status:
            query = query.where(func.lower(Activity.status) == status.lower())
        if source:
            query = query.where(func.lower(Activity.source) == source.lower())
        if course_code:
            query = query.where(func.lower(Activity.course_code) == course_code.lower())
        if room_id is not None:
            query = query.where(Activity.room_id == room_id)
        if unassigned_only:
            query = query.where(Activity.room_id.is_(None))
        # Half-open [start, end) overlap: end_time > start and start_time < end.
        if start is not None:
            query = query.where(Activity.end_time > start)
        if end is not None:
            query = query.where(Activity.start_time < end)
        return list(db.session.scalars(query))

    def find_in_rooms(self, room_ids, start, end, *, statuses=("scheduled", "published")):
        """Activities assigned to any of room_ids overlapping [start, end)."""
        room_ids = list(room_ids)
        if not room_ids:
            return []
        query = (
            db.select(Activity)
            .where(
                Activity.room_id.in_(room_ids),
                Activity.start_time < end,
                Activity.end_time > start,
            )
            .order_by(Activity.room_id, Activity.start_time, Activity.id)
        )
        if statuses:
            query = query.where(Activity.status.in_(statuses))
        return list(db.session.scalars(query))

    def find_overlapping(
        self,
        room_id,
        start,
        end,
        *,
        statuses=("scheduled", "published"),
        exclude_activity_id=None,
    ):
        """Activities in a single room that share at least one minute with [start, end)."""
        query = (
            db.select(Activity)
            .where(
                Activity.room_id == room_id,
                Activity.start_time < end,
                Activity.end_time > start,
            )
            .order_by(Activity.start_time, Activity.id)
        )
        if statuses:
            query = query.where(Activity.status.in_(statuses))
        if exclude_activity_id is not None:
            query = query.where(Activity.id != exclude_activity_id)
        return list(db.session.scalars(query))

    def add(self, activity, *, commit=True):
        db.session.add(activity)
        if commit:
            db.session.commit()
        else:
            db.session.flush()
        return activity

    def upsert_by_external_id(
        self,
        external_id,
        data,
        *,
        required_equipment=None,
        commit=True,
    ):
        """Insert a new activity or update the existing one matching external_id.

        Returns a (activity, created) tuple. Pass commit=False to batch multiple
        upserts inside a single transaction and finalize with save() or rollback().
        """
        if not external_id or not isinstance(external_id, str) or not external_id.strip():
            raise ValueError("external_id must be a non-empty string.")
        invalid_fields = set(data) - UPDATABLE_FIELDS
        if invalid_fields:
            bad = ", ".join(sorted(invalid_fields))
            raise ValueError(f"Unsupported Activity field(s): {bad}")

        key = external_id.strip()
        existing = self.get_by_external_id(key)
        if existing is None:
            activity = Activity(external_id=key, **data)
            if required_equipment is not None:
                activity.required_equipment = list(required_equipment)
            db.session.add(activity)
            created = True
        else:
            activity = existing
            for field, value in data.items():
                setattr(activity, field, value)
            if required_equipment is not None:
                activity.required_equipment = list(required_equipment)
            created = False

        if commit:
            db.session.commit()
        else:
            db.session.flush()
        return activity, created

    def delete(self, activity, *, commit=True):
        db.session.delete(activity)
        if commit:
            db.session.commit()
        else:
            db.session.flush()

    def delete_by_source(self, source, *, commit=True):
        """Delete all activities imported from a given source and return the removed count."""
        activities = list(
            db.session.scalars(
                db.select(Activity).where(func.lower(Activity.source) == source.lower())
            )
        )
        for activity in activities:
            db.session.delete(activity)
        if commit:
            db.session.commit()
        else:
            db.session.flush()
        return len(activities)

    def count(self, *, status=None, source=None):
        query = db.select(func.count()).select_from(Activity)
        if status:
            query = query.where(func.lower(Activity.status) == status.lower())
        if source:
            query = query.where(func.lower(Activity.source) == source.lower())
        return db.session.scalar(query)

    def save(self):
        db.session.commit()

    def rollback(self):
        db.session.rollback()

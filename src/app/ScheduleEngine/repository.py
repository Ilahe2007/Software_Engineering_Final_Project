"""Persistence and availability source for academic schedules."""

from ..availability.slots import BusySlot
from ..extensions import db
from ..models import Activity


class ScheduleDraft(db.Model):
    __tablename__ = "schedule_drafts"

    id = db.Column(db.Integer, primary_key=True)
    status = db.Column(db.String(12), nullable=False, default="draft")
    report = db.Column(db.JSON, nullable=False)
    activity_snapshot = db.Column(db.JSON, nullable=False)


class ScheduleRepository:
    def save_draft(self, report, activity_snapshot):
        draft = ScheduleDraft(report=report, activity_snapshot=activity_snapshot)
        db.session.add(draft)
        db.session.commit()
        return draft

    def get_draft(self, schedule_id, *, lock=False):
        return db.session.get(ScheduleDraft, schedule_id, with_for_update=lock, populate_existing=lock)

    def claim_draft(self, schedule_id):
        """Claim publication atomically. The status change rolls back if validation fails."""
        result = db.session.execute(
            db.update(ScheduleDraft)
            .where(ScheduleDraft.id == schedule_id, ScheduleDraft.status == "draft")
            .values(status="published")
        )
        return result.rowcount == 1

    def draft_activities(self, activity_ids=None):
        query = db.select(Activity).where(Activity.status == "draft")
        if activity_ids is not None:
            query = query.where(Activity.id.in_(activity_ids)).order_by(Activity.id).with_for_update()
        return list(db.session.scalars(query))

    def commit(self):
        db.session.commit()

    def rollback(self):
        db.session.rollback()


class PublishedActivityBusySource:
    def busy_slots(self, room_ids, start, end):
        query = db.select(Activity).where(
            Activity.room_id.in_(room_ids),
            Activity.status == "published",
            Activity.start_time < end,
            Activity.end_time > start,
        )
        return [
            BusySlot(activity.room_id, activity.start_time, activity.end_time, activity.kind, activity.title)
            for activity in db.session.scalars(query)
        ]

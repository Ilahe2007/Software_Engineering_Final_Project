"""Store and read notifications and audit records."""
from sqlalchemy import literal, null, union_all
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import AuditRecord, Notification, ScheduleNotification
from .user_repository import UserRepository


class EventRecordRepository:
    """Repository for notification and audit records."""

    def add_once(self, record, identity):
        """Use the primary key to make repeated or concurrent delivery idempotent."""
        db.session.add(record)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if db.session.get(type(record), identity) is None:
                raise

    def add_schedule_notifications(self, user_ids, event_id, occurred_at, schedule_id, message):
        recipients = UserRepository.select_active_schedule_participant_ids(user_ids)
        records = recipients.add_columns(
            literal(event_id), literal(occurred_at), literal(schedule_id), literal(message),
        )
        # Store each publication's notifications in one transaction, even on repeated delivery.
        insert = postgresql_insert if db.engine.dialect.name == "postgresql" else sqlite_insert
        statement = insert(ScheduleNotification).from_select(
            ("user_id", "event_id", "occurred_at", "schedule_id", "message"), records,
        ).on_conflict_do_nothing(index_elements=("user_id", "event_id"))
        db.session.execute(statement)
        db.session.commit()

    def notifications_for_user(self, user_id, limit, offset):
        booking_records = db.select(
            Notification.event_id,
            Notification.event_type,
            Notification.occurred_at,
            Notification.message,
            Notification.booking_id,
            null().label("schedule_id"),
        ).where(Notification.user_id == user_id)
        schedule_records = db.select(
            ScheduleNotification.event_id,
            literal("SchedulePublished").label("event_type"),
            ScheduleNotification.occurred_at,
            ScheduleNotification.message,
            null().label("booking_id"),
            ScheduleNotification.schedule_id,
        ).where(ScheduleNotification.user_id == user_id)
        records = union_all(booking_records, schedule_records).subquery()
        query = (
            db.select(records)
            .order_by(records.c.occurred_at.desc(), records.c.event_id.desc())
            .limit(limit)
            .offset(offset)
        )
        return db.session.execute(query).mappings().all()

    def audit_log(self, limit, offset):
        query = (
            db.select(AuditRecord)
            .order_by(AuditRecord.occurred_at.desc(), AuditRecord.event_id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(db.session.scalars(query))

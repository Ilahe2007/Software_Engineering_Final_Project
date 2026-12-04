"""Store and read notifications and audit records."""
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import AuditRecord, Notification


class EventRecordRepository:
    def add_once(self, record, identity):
        """Use the primary key to make repeated or concurrent delivery idempotent."""
        db.session.add(record)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if db.session.get(type(record), identity) is None:
                raise

    def notifications_for_user(self, user_id, limit, offset):
        query = (
            db.select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.occurred_at.desc(), Notification.event_id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(db.session.scalars(query))

    def audit_log(self, limit, offset):
        query = (
            db.select(AuditRecord)
            .order_by(AuditRecord.occurred_at.desc(), AuditRecord.event_id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(db.session.scalars(query))

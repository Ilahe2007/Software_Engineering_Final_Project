"""Persistent notifications and audit records produced by domain events."""
from ..extensions import db


class Notification(db.Model):
    __tablename__ = "notifications"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    event_id = db.Column(db.String(36), primary_key=True)
    event_type = db.Column(db.String(32), nullable=False)
    occurred_at = db.Column(db.DateTime, nullable=False)  # UTC
    booking_id = db.Column(db.Integer, nullable=False)
    message = db.Column(db.Text, nullable=False)

    __table_args__ = (db.Index("ix_notifications_user_time", "user_id", "occurred_at", "event_id"),)


class ScheduleNotification(db.Model):
    __tablename__ = "schedule_notifications"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    event_id = db.Column(db.String(36), primary_key=True)
    occurred_at = db.Column(db.DateTime, nullable=False)  # UTC
    schedule_id = db.Column(db.Integer, nullable=False)
    message = db.Column(db.Text, nullable=False)

    __table_args__ = (db.Index("ix_schedule_notifications_user_time", "user_id", "occurred_at", "event_id"),)


class AuditRecord(db.Model):
    __tablename__ = "audit_records"

    event_id = db.Column(db.String(36), primary_key=True)
    event_type = db.Column(db.String(32), nullable=False)
    occurred_at = db.Column(db.DateTime, nullable=False, index=True)  # UTC
    # Keep the actor ID as historical data even if the account is removed.
    actor_user_id = db.Column(db.Integer, nullable=False)
    details = db.Column(db.JSON, nullable=False)

    def to_dict(self):
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "occurred_at": f"{self.occurred_at.isoformat()}Z",
            "actor_user_id": self.actor_user_id,
            "details": self.details,
        }

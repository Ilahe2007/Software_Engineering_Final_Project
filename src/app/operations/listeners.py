"""Observer listeners for committed booking and schedule events."""
from datetime import UTC

from ..models import AuditRecord, Notification
from ..repositories.event_record_repository import EventRecordRepository

BOOKING_MESSAGES = {
    "BookingCreated": "Your booking “{title}” was confirmed.",
    "BookingCancelled": "Your booking “{title}” was cancelled.",
    "BookingRescheduled": "Your booking “{title}” was changed.",
}


def notify_booking_owner(event):
    booking = event.payload["booking"]
    notification = Notification(
        user_id=booking["user_id"],
        event_id=event.event_id,
        event_type=event.event_type,
        occurred_at=event.occurred_at.astimezone(UTC).replace(tzinfo=None),
        booking_id=booking["id"],
        message=BOOKING_MESSAGES[event.event_type].format(title=booking["title"]),
    )
    EventRecordRepository().add_once(notification, (notification.user_id, notification.event_id))


class ScheduleNotificationListener:
    """Observer that delivers a published schedule event to its affected accounts."""

    def __init__(self, records):
        self._records = records

    def __call__(self, event):
        user_ids = event.payload.get("recipient_user_ids")
        if not user_ids:
            return
        self._records.add_schedule_notifications(
            user_ids=user_ids,
            event_id=event.event_id,
            occurred_at=event.occurred_at.astimezone(UTC).replace(tzinfo=None),
            schedule_id=event.payload["schedule"]["id"],
            message="An academic schedule was published for one or more of your activities.",
        )


def record_audit_event(event):
    if event.event_type == "SchedulePublished":
        schedule = event.payload["schedule"]
        details = {"schedule": {"id": schedule["id"], "assignment_count": schedule["assignment_count"]}}
    else:
        booking = event.payload["booking"]
        details = {"booking": {field: booking[field] for field in ("id", "user_id", "room_id")}}

    record = AuditRecord(
        event_id=event.event_id,
        event_type=event.event_type,
        occurred_at=event.occurred_at.astimezone(UTC).replace(tzinfo=None),
        actor_user_id=event.actor_user_id,
        details=details,
    )
    EventRecordRepository().add_once(record, record.event_id)


def register_event_listeners(publisher):
    for event_type in BOOKING_MESSAGES:
        publisher.subscribe(event_type, record_audit_event)
        publisher.subscribe(event_type, notify_booking_owner)
    publisher.subscribe("SchedulePublished", record_audit_event)
    publisher.subscribe("SchedulePublished", ScheduleNotificationListener(EventRecordRepository()))

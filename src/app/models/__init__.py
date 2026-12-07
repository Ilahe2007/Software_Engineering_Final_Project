"""All SQLAlchemy models. Import them here so db.create_all() sees every table.

Part C owns the data model from here on (migrations, Activity...). User and
Booking were started in Part B because login and booking need them.
"""
from .activity import ACTIVITY_KINDS, ACTIVITY_STATUSES, Activity, activity_equipment
from .booking import BOOKING_STATUSES, Booking
from .event_record import AuditRecord, Notification, ScheduleNotification
from .room import Equipment, Room, RoomType, room_equipment
from .user import ROLES, User

__all__ = [
    "ACTIVITY_KINDS",
    "ACTIVITY_STATUSES",
    "Activity",
    "AuditRecord",
    "BOOKING_STATUSES",
    "Booking",
    "Equipment",
    "Notification",
    "ROLES",
    "Room",
    "RoomType",
    "ScheduleNotification",
    "User",
    "activity_equipment",
    "room_equipment",
]

"""Event envelope shared by Part E publishers and listeners."""
from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import MappingProxyType
from typing import Any, Literal, Mapping
from uuid import uuid4

EVENT_TYPES = ("BookingCreated", "BookingCancelled", "BookingRescheduled", "SchedulePublished")
EventType = Literal["BookingCreated", "BookingCancelled", "BookingRescheduled", "SchedulePublished"]


@dataclass(frozen=True)
class DomainEvent:
    """A committed domain change represented by the Part E event contract."""

    event_type: EventType
    actor_user_id: int
    payload: Mapping[str, Any]
    event_id: str = field(default_factory=lambda: str(uuid4()))
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self):
        if self.event_type not in EVENT_TYPES:
            raise ValueError(f"Unknown event type: {self.event_type}")
        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None:
            raise ValueError("occurred_at must be timezone-aware (UTC).")
        reserved = {"event_id", "event_type", "occurred_at", "actor_user_id"}
        if reserved.intersection(self.payload):
            raise ValueError("payload cannot override common event envelope fields.")
        object.__setattr__(self, "payload", MappingProxyType(dict(self.payload)))

    def to_dict(self):
        """Return the JSON-compatible common envelope and event-specific payload."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "occurred_at": self.occurred_at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
            "actor_user_id": self.actor_user_id,
            **self.payload,
        }

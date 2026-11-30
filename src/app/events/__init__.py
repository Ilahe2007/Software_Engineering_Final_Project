"""In-process domain events for notifications and operational listeners."""

from .event import EVENT_TYPES, DomainEvent

__all__ = ["EVENT_TYPES", "DomainEvent"]

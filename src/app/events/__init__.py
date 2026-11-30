"""In-process domain events for notifications and operational listeners."""

from flask import current_app

from .event import EVENT_TYPES, DomainEvent, EventType
from .publisher import EventListener, EventPublisher

__all__ = [
    "EVENT_TYPES",
    "DomainEvent",
    "EventListener",
    "EventPublisher",
    "EventType",
    "get_event_publisher",
]


def get_event_publisher():
    """Return the publisher bound to the active Flask application."""
    return current_app.extensions["event_publisher"]

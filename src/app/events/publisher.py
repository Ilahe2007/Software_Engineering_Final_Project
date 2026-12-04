"""Observer publisher that dispatches committed domain events to listeners."""
import logging
from collections import defaultdict
from collections.abc import Callable
from contextlib import nullcontext

from .event import EVENT_TYPES, DomainEvent, EventType

EventListener = Callable[[DomainEvent], None]


class EventPublisher:
    """In-process Observer registry for the application's domain event listeners."""

    def __init__(self, logger=None, listener_context=nullcontext):
        self._listeners = defaultdict(list)
        self._logger = logger or logging.getLogger(__name__)
        self._listener_context = listener_context

    def subscribe(self, event_type: EventType, listener: EventListener):
        """Register a listener once for an event type."""
        if event_type not in EVENT_TYPES:
            raise ValueError(f"Unknown event type: {event_type}")
        if not callable(listener):
            raise TypeError("listener must be callable")
        if listener not in self._listeners[event_type]:
            self._listeners[event_type].append(listener)

    def unsubscribe(self, event_type: EventType, listener: EventListener):
        """Remove a listener; return whether it was registered."""
        if event_type not in EVENT_TYPES:
            raise ValueError(f"Unknown event type: {event_type}")
        try:
            self._listeners[event_type].remove(listener)
        except ValueError:
            return False
        return True

    def publish(self, event: DomainEvent):
        """Notify a snapshot of listeners, logging failures and continuing dispatch."""
        if not isinstance(event, DomainEvent):
            raise TypeError("event must be a DomainEvent")

        for listener in tuple(self._listeners[event.event_type]):
            try:
                with self._listener_context():
                    listener(event)
            except Exception:
                self._logger.exception(
                    "Domain event listener failed: event_type=%s event_id=%s",
                    event.event_type,
                    event.event_id,
                )

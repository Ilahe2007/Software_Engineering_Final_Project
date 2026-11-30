"""Tests for the Part E event envelope and Observer publisher."""
from datetime import datetime, timedelta, timezone

import pytest

from app.events import DomainEvent, EventPublisher, get_event_publisher


def test_domain_event_serializes_common_envelope_and_payload():
    event = DomainEvent(
        event_type="BookingCreated",
        actor_user_id=12,
        payload={"booking": {"id": 34, "user_id": 12}},
        event_id="event-1",
        occurred_at=datetime(2026, 11, 30, 9, 0, tzinfo=timezone(timedelta(hours=4))),
    )

    assert event.to_dict() == {
        "event_id": "event-1",
        "event_type": "BookingCreated",
        "occurred_at": "2026-11-30T05:00:00Z",
        "actor_user_id": 12,
        "booking": {"id": 34, "user_id": 12},
    }
    with pytest.raises(TypeError):
        event.payload["booking"] = {"id": 99}


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"event_type": "UnknownEvent"}, "Unknown event type"),
        ({"occurred_at": datetime(2026, 11, 30, 9, 0)}, "timezone-aware"),
        ({"payload": {"actor_user_id": 99}}, "cannot override"),
    ],
)
def test_domain_event_rejects_invalid_envelope_values(kwargs, message):
    values = {
        "event_type": "BookingCreated",
        "actor_user_id": 12,
        "payload": {"booking": {"id": 34}},
    }
    values.update(kwargs)

    with pytest.raises(ValueError, match=message):
        DomainEvent(**values)


def test_publisher_dispatches_by_event_type_and_removes_listener():
    publisher = EventPublisher()
    received = []
    listener = received.append
    publisher.subscribe("BookingCreated", listener)
    publisher.subscribe("BookingCreated", listener)
    publisher.subscribe("BookingCancelled", received.append)

    event = DomainEvent("BookingCreated", 12, {"booking": {"id": 34}})
    publisher.publish(event)

    assert received == [event]
    assert publisher.unsubscribe("BookingCreated", listener) is True
    assert publisher.unsubscribe("BookingCreated", listener) is False
    publisher.publish(event)
    assert received == [event]


def test_listener_failure_is_logged_and_other_listeners_still_run(caplog):
    publisher = EventPublisher()
    received = []

    def failing_listener(event):
        raise RuntimeError("listener unavailable")

    publisher.subscribe("SchedulePublished", failing_listener)
    publisher.subscribe("SchedulePublished", received.append)
    event = DomainEvent("SchedulePublished", 7, {"schedule": {"id": 2, "assignment_count": 10}})

    publisher.publish(event)

    assert received == [event]
    assert "Domain event listener failed" in caplog.text
    assert "event_type=SchedulePublished" in caplog.text


def test_app_factory_registers_and_exposes_event_publisher(app):
    publisher = app.extensions["event_publisher"]

    with app.app_context():
        assert get_event_publisher() is publisher

"""Where busy time comes from.

The availability Facade does not know about lectures, exams or bookings. It
asks every registered "busy source" for the slots that overlap a time window.
Each other part plugs its own data in, without touching Part A's code:

    # Part C, in create_app(), after the Activity model exists:
    register_busy_source(app, ActivityBusySource())   # lectures + exams

    # Part B, in create_app(), after the Booking model exists:
    register_busy_source(app, BookingBusySource())    # confirmed bookings

A source only needs one method, busy_slots(room_ids, start, end), that returns
a list of BusySlot.
"""
from typing import Protocol

from .slots import BusySlot


class BusySource(Protocol):
    def busy_slots(self, room_ids, start, end) -> list[BusySlot]:
        ...


def register_busy_source(app, source):
    app.extensions["busy_sources"].append(source)


class StaticBusySource:
    """Keeps slots in a plain list. Used by tests and for demos before real data exists."""

    def __init__(self, slots=None):
        self.slots = list(slots or [])

    def busy_slots(self, room_ids, start, end):
        wanted = set(room_ids)
        return [slot for slot in self.slots if slot.room_id in wanted and slot.overlaps(start, end)]

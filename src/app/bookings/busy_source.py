"""Confirmed bookings as a source of busy time for the availability Facade (Part A).

Registered in create_app() with register_busy_source(). After that, /availability
shows booked rooms as busy, and every other user of AvailabilityService sees them too.
"""
from ..availability.slots import BusySlot
from ..repositories import BookingRepository

BOOKING_KIND = "booking"


class BookingBusySource:
    def __init__(self, bookings=None):
        self._bookings = bookings or BookingRepository()

    def busy_slots(self, room_ids, start, end):
        room_ids = list(room_ids)
        if not room_ids:
            return []
        # /availability is public, so a booking shows only as "busy". Its title and
        # its author stay private: a student's event is nobody else's business.
        return [
            BusySlot(booking.room_id, booking.start_time, booking.end_time, BOOKING_KIND)
            for booking in self._bookings.find_confirmed_in_rooms(room_ids, start, end)
        ]

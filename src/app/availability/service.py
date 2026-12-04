"""AvailabilityService.

Design pattern: Facade. Lectures, exams and bookings live in different tables
owned by different parts of the team. Callers (the /availability endpoint,
Part B's booking checks, the UI) only ask simple questions here:

    service.day_view(day, ...)          -> each room with busy and free times
    service.free_rooms(start, end, ...) -> rooms free for the whole window
    service.is_free(room_id, start, end)-> True or False

and never deal with where the busy time comes from.
"""
from datetime import datetime, time

from flask import current_app

from ..repositories import RoomRepository
from .slots import free_ranges


class OutsideOpeningHours(ValueError):
    pass


class AvailabilityService:
    def __init__(self, room_repository, sources, opening_hour=8, closing_hour=20):
        self.rooms = room_repository
        self.sources = list(sources)
        self.opening_hour = opening_hour
        self.closing_hour = closing_hour

    def opening_window(self, day):
        return (
            datetime.combine(day, time(self.opening_hour)),
            datetime.combine(day, time(self.closing_hour)),
        )

    def check_window(self, start, end):
        """Raise OutsideOpeningHours unless [start, end) is a valid same-day window in opening hours."""
        if start.tzinfo is not None or end.tzinfo is not None:
            raise ValueError("use local university time without a timezone")
        if start >= end:
            raise OutsideOpeningHours("start must be before end")
        if start.date() != end.date():
            raise OutsideOpeningHours("start and end must be on the same day")
        open_at, close_at = self.opening_window(start.date())
        if start < open_at or end > close_at:
            raise OutsideOpeningHours(
                f"rooms can only be used between {self.opening_hour:02d}:00 and {self.closing_hour:02d}:00"
            )

    def _busy_by_room(self, rooms, start, end):
        room_ids = [room.id for room in rooms]
        busy = {room_id: [] for room_id in room_ids}
        for source in self.sources:
            for slot in source.busy_slots(room_ids, start, end):
                # Filter again in case a source returns more than asked for.
                if slot.room_id in busy and slot.overlaps(start, end):
                    busy[slot.room_id].append(slot)
        for slots in busy.values():
            slots.sort(key=lambda slot: (slot.start, slot.end))
        return busy

    @staticmethod
    def _day_entry(room, slots, start, end):
        free = free_ranges([(s.start, s.end) for s in slots], start, end)
        return {
            "room": room.to_dict(),
            "busy": [slot.to_dict() for slot in slots],
            "free": [
                {"start": a.isoformat(timespec="minutes"), "end": b.isoformat(timespec="minutes")}
                for a, b in free
            ],
        }

    def day_timelines(self, day, **filters):
        """Return opening hours and the busy slots for each matching room."""
        rooms = self.rooms.list_rooms(**filters)
        start, end = self.opening_window(day)
        busy = self._busy_by_room(rooms, start, end)
        return start, end, [(room, busy[room.id]) for room in rooms]

    def day_view(self, day, **filters):
        start, end, timelines = self.day_timelines(day, **filters)
        return [self._day_entry(room, slots, start, end) for room, slots in timelines]

    def room_day(self, room, day):
        start, end = self.opening_window(day)
        busy = self._busy_by_room([room], start, end)
        return self._day_entry(room, busy[room.id], start, end)

    def free_rooms(self, start, end, **filters):
        self.check_window(start, end)
        rooms = self.rooms.list_rooms(**filters)
        busy = self._busy_by_room(rooms, start, end)
        return [room for room in rooms if not busy[room.id]]

    def is_free(self, room_id, start, end):
        """For Part B: call this inside the booking transaction, right before saving."""
        try:
            self.check_window(start, end)
        except OutsideOpeningHours:
            return False
        room = self.rooms.get(room_id)
        if room is None or not room.is_active:
            return False
        return not self.has_busy_slots(room, start, end)

    def has_busy_slots(self, room, start, end):
        """Check registered sources for an already-loaded room and time window."""
        return bool(self._busy_by_room([room], start, end)[room.id])


def get_availability_service():
    """Build the service for the current app, with every registered busy source."""
    return AvailabilityService(
        room_repository=RoomRepository(),
        sources=current_app.extensions["busy_sources"],
        opening_hour=current_app.config["OPENING_HOUR"],
        closing_hour=current_app.config["CLOSING_HOUR"],
    )

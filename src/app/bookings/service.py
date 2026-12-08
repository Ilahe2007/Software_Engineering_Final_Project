"""Creating, listing, changing and cancelling bookings."""
from datetime import datetime

from flask import current_app
from werkzeug.exceptions import Conflict, HTTPException, NotFound

from ..availability.service import AvailabilityService, get_availability_service
from ..errors import ValidationError
from ..events import DomainEvent, EventType, get_event_publisher
from ..models import Booking
from ..repositories import BookingRepository
from .busy_source import BookingBusySource
from .checks import BookingRequest, build_booking_chain


def publish_booking_event(event_type: EventType, booking: Booking, actor_user_id: int, previous=None):
    """Tell the listeners (notifications, audit) about a booking change. Call only after the commit."""
    details = {
        "id": booking.id,
        "user_id": booking.user_id,
        "room_id": booking.room_id,
        "title": booking.title,
        "start": booking.start_time.isoformat(timespec="minutes"),
        "end": booking.end_time.isoformat(timespec="minutes"),
    }
    if event_type in ("BookingCreated", "BookingRescheduled"):
        details["attendees"] = booking.attendees
    payload = {"booking": details}
    if previous is not None:
        payload["previous"] = previous
    get_event_publisher().publish(DomainEvent(event_type, actor_user_id, payload))


def _busy_outside_bookings(room, start, end):
    """Lectures, exams and any other busy time except bookings.

    Bookings are checked by OverlapCheck, which can leave out the booking being
    moved. Asking every source would make the booking clash with its own old slot.
    """
    service = get_availability_service()
    others = [source for source in service.sources if not isinstance(source, BookingBusySource)]
    return AvailabilityService(service.rooms, others, service.opening_hour, service.closing_hour).has_busy_slots(
        room, start, end
    )


class BookingService:
    def __init__(self, opening_hour, closing_hour, bookings=None):
        self._bookings = bookings or BookingRepository()
        self._chain = build_booking_chain(self._bookings, opening_hour, closing_hour)

    def create(self, user, data):
        """Check and save a booking in ONE transaction, so it cannot race another request.

        1. Lock the room row (PostgreSQL: SELECT ... FOR UPDATE).
        2. Run the chain of checks, including the overlap check.
        3. Save the booking; the commit releases the lock.
        A second request for the same room waits at step 1 and then sees this booking at step 2.
        """
        try:
            room = self._bookings.lock_room(data["room_id"])
            if room is None:
                raise NotFound(f"Room {data['room_id']} not found.")
            if not room.is_active:
                raise ValidationError({"room_id": f"room {room.code} is no longer in use"})
            self._chain.handle(BookingRequest(
                room=room,
                start=data["start"],
                end=data["end"],
                attendees=data["attendees"],
                required_room_type=data["room_type"],
                required_equipment=data["equipment"],
            ))
            if get_availability_service().has_busy_slots(room, data["start"], data["end"]):
                raise Conflict(f"Room {room.code} is already occupied during this time.")
        except (HTTPException, ValidationError):
            self._bookings.rollback()  # releases the room lock straight away
            raise

        booking = Booking(
            user_id=user.id,
            room_id=room.id,
            title=data["title"],
            attendees=data["attendees"],
            start_time=data["start"],
            end_time=data["end"],
            status="confirmed",
        )
        self._bookings.add(booking)
        current_app.logger.info("Booking created: booking_id=%s user_id=%s room_id=%s", booking.id, user.id, room.id)
        publish_booking_event("BookingCreated", booking, user.id)
        return booking

    def list_for_user(self, user, status=None):
        return self._bookings.list_for_user(user.id, status)

    def _get_visible(self, user, booking_id):
        booking = self._bookings.get(booking_id)
        # Someone else's booking gets the same 404 as a booking that does not exist.
        # A 403 would confirm that the id exists (OWASP API1: Broken Object Level Authorization).
        if booking is None or (booking.user_id != user.id and user.role != "admin"):
            raise NotFound(f"Booking {booking_id} not found.")
        return booking

    def reschedule(self, user, booking_id, changes):
        """Move a booking to another time or room, or change its details, in ONE transaction.

        The new version goes through the same chain of checks as a new booking, with the
        new room locked first. The booking keeps its slot until the change is saved, so
        nobody can take the old or the new time in between.
        """
        booking = self._get_visible(user, booking_id)
        if booking.status == "cancelled":
            raise Conflict("A cancelled booking cannot be changed.")
        if booking.start_time <= datetime.now():
            raise Conflict("A booking that has already started cannot be changed.")

        previous = {
            "room_id": booking.room_id,
            "start": booking.start_time.isoformat(timespec="minutes"),
            "end": booking.end_time.isoformat(timespec="minutes"),
        }
        values = {
            "room_id": changes.get("room_id", booking.room_id),
            "title": changes.get("title", booking.title),
            "attendees": changes.get("attendees", booking.attendees),
            "start_time": changes.get("start", booking.start_time),
            "end_time": changes.get("end", booking.end_time),
        }
        try:
            room = self._bookings.lock_room(values["room_id"])
            if room is None:
                raise NotFound(f"Room {values['room_id']} not found.")
            if not room.is_active:
                raise ValidationError({"room_id": f"room {room.code} is no longer in use"})
            self._chain.handle(BookingRequest(
                room=room,
                start=values["start_time"],
                end=values["end_time"],
                attendees=values["attendees"],
                required_room_type=changes["room_type"],
                required_equipment=changes["equipment"],
                replaces_booking_id=booking.id,
            ))
            if _busy_outside_bookings(room, values["start_time"], values["end_time"]):
                raise Conflict(f"Room {room.code} is already occupied during this time.")
        except (HTTPException, ValidationError):
            self._bookings.rollback()
            raise

        if not self._bookings.reschedule(booking.id, values):
            raise Conflict("This booking was cancelled in the meantime.")
        booking = self._bookings.get(booking.id)
        current_app.logger.info(
            "Booking changed: booking_id=%s by user_id=%s room_id=%s -> %s",
            booking.id, user.id, previous["room_id"], booking.room_id,
        )
        publish_booking_event("BookingRescheduled", booking, user.id, previous=previous)
        return booking

    def cancel(self, user, booking_id):
        booking = self._get_visible(user, booking_id)
        if booking.status == "cancelled":
            raise Conflict("This booking is already cancelled.")
        if booking.start_time <= datetime.now():
            raise Conflict("A booking that has already started cannot be cancelled.")

        if not self._bookings.cancel(booking.id, datetime.now()):
            raise Conflict("This booking is already cancelled.")
        current_app.logger.info("Booking cancelled: booking_id=%s by user_id=%s", booking.id, user.id)
        publish_booking_event("BookingCancelled", booking, user.id)
        return booking

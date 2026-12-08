"""All database access for bookings."""
from ..extensions import db
from ..models import Booking, Room


class BookingRepository:
    def get(self, booking_id):
        return db.session.get(Booking, booking_id)

    def list_for_user(self, user_id, status=None):
        query = db.select(Booking).where(Booking.user_id == user_id).order_by(Booking.start_time)
        if status:
            query = query.where(Booking.status == status)
        return list(db.session.scalars(query))

    def lock_room(self, room_id):
        """Load the room and lock its row until the transaction ends (commit or rollback).

        On PostgreSQL, SELECT ... FOR UPDATE makes a second booking request for the
        same room wait here until the first one is committed. Its overlap check then
        sees the first booking, so two people cannot book the same slot at once.
        SQLite (local development and tests) ignores FOR UPDATE.
        """
        return db.session.scalar(db.select(Room).where(Room.id == room_id).with_for_update())

    def find_overlapping(self, room_id, start, end, ignore_booking_id=None):
        """Confirmed bookings of this room that share at least one minute with [start, end).

        ignore_booking_id leaves out the booking being moved, so it does not clash with itself.
        """
        query = (
            db.select(Booking)
            .where(
                Booking.room_id == room_id,
                Booking.status == "confirmed",
                Booking.start_time < end,
                Booking.end_time > start,
            )
            .order_by(Booking.start_time)
        )
        if ignore_booking_id is not None:
            query = query.where(Booking.id != ignore_booking_id)
        return list(db.session.scalars(query))

    def find_confirmed_in_rooms(self, room_ids, start, end):
        """Confirmed bookings of any of these rooms that overlap [start, end). One query for all rooms."""
        query = (
            db.select(Booking)
            .where(
                Booking.room_id.in_(room_ids),
                Booking.status == "confirmed",
                Booking.start_time < end,
                Booking.end_time > start,
            )
            .order_by(Booking.room_id, Booking.start_time)
        )
        return list(db.session.scalars(query))

    def future_confirmed_for_user(self, user_id, now):
        """This user's confirmed bookings that have not started yet."""
        query = (
            db.select(Booking)
            .where(Booking.user_id == user_id, Booking.status == "confirmed", Booking.start_time > now)
            .order_by(Booking.start_time)
        )
        return list(db.session.scalars(query))

    def add(self, booking):
        db.session.add(booking)
        db.session.commit()
        return booking

    def cancel(self, booking_id, cancelled_at):
        """Commit cancellation only if this request changes a confirmed booking."""
        result = db.session.execute(
            db.update(Booking)
            .where(Booking.id == booking_id, Booking.status == "confirmed")
            .values(status="cancelled", cancelled_at=cancelled_at)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount == 0:
            db.session.rollback()
            return False
        db.session.commit()
        return True

    def reschedule(self, booking_id, values):
        """Commit the new room, time or details only if the booking is still confirmed."""
        result = db.session.execute(
            db.update(Booking)
            .where(Booking.id == booking_id, Booking.status == "confirmed")
            .values(**values)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount == 0:
            db.session.rollback()
            return False
        db.session.commit()
        return True

    def rollback(self):
        """End the transaction without saving. Releases the room lock taken by lock_room()."""
        db.session.rollback()

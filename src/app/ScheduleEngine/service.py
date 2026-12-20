"""Generate, review and publish academic room assignments."""

from collections import defaultdict
from dataclasses import asdict

from flask import current_app
from werkzeug.exceptions import Conflict, NotFound

from ..errors import ValidationError
from ..events import DomainEvent, get_event_publisher
from ..repositories import BookingRepository, RoomRepository, UserRepository
from .allocator import Activity, GreedyAllocator, Room
from .constraints import TimeInterval
from .repository import ScheduleRepository


def _activity_record(activity):
    return Activity(
        activity.id,
        TimeInterval(activity.start_time, activity.end_time),
        activity.expected_attendance,
        activity.required_room_type.name if activity.required_room_type else None,
        {item.name for item in activity.required_equipment},
    )


def _room_record(room):
    return Room(room.id, room.capacity, room.room_type.name, {item.name for item in room.equipment})


def _snapshot(activity):
    return {
        "start": activity.interval.start.isoformat(),
        "end": activity.interval.end.isoformat(),
        "attendance": activity.expected_attendance,
        "room_type": activity.required_room_type,
        "equipment": sorted(activity.required_equipment),
    }


class ScheduleService:
    def __init__(self):
        self.schedules = ScheduleRepository()
        self.rooms = RoomRepository()
        self.bookings = BookingRepository()
        self.users = UserRepository()
        self.strategy = GreedyAllocator()

    def _blocked(self, rooms, activities):
        if not rooms or not activities:
            return {}
        start = min(activity.interval.start for activity in activities)
        end = max(activity.interval.end for activity in activities)
        room_ids = {room.id for room in rooms}
        blocked = defaultdict(list)
        for source in current_app.extensions["busy_sources"]:
            for slot in source.busy_slots(room_ids, start, end):
                if slot.room_id in room_ids and slot.overlaps(start, end):
                    blocked[slot.room_id].append(TimeInterval(slot.start, slot.end))
        for room_id in room_ids:
            blocked[room_id].extend(
                TimeInterval(booking.start_time, booking.end_time)
                for booking in self.bookings.find_overlapping(room_id, start, end)
            )
        return blocked

    def generate(self):
        activities = [_activity_record(activity) for activity in self.schedules.draft_activities()]
        if not activities:
            raise Conflict("There are no draft activities to schedule.")
        rooms = [_room_record(room) for room in self.rooms.list_rooms()]
        result = self.strategy.allocate(activities, rooms, blocked_by_room=self._blocked(rooms, activities))
        report = self._report(result)
        draft = self.schedules.save_draft(report, {str(activity.id): _snapshot(activity) for activity in activities})
        return {"schedule_id": draft.id, "status": draft.status, **draft.report}

    @staticmethod
    def _report(result):
        return {
            "assignments": [
                {"activity_id": activity_id, "room_id": room_id}
                for activity_id, room_id in result.assignments.items()
            ],
            "unassigned_activity_ids": result.unassigned_activity_ids,
            "conflicts": [asdict(conflict) for conflict in result.conflicts],
            "runtime_seconds": result.runtime_seconds,
        }

    def reassign(self, schedule_id, activity_id, room_id):
        try:
            draft = self._get_draft(schedule_id, lock=True)
            if draft.status != "draft":
                raise Conflict("Published schedules cannot be edited.")
            if str(activity_id) not in draft.activity_snapshot:
                raise NotFound("This activity is not in the draft.")
            fixed = {item["activity_id"]: item["room_id"] for item in draft.report["assignments"]}
            fixed[activity_id] = room_id
            remaining = [i for i in draft.report["unassigned_activity_ids"] if i != activity_id]
            rooms = self.rooms.list_rooms() if remaining else []
            _, records, blocked = self._validate_assignments(fixed, draft.activity_snapshot, rooms)
            # Preserve every other proposed room. A move can free space for an unresolved activity.
            result = self.strategy.allocate(
                [records[i] for i in remaining], [_room_record(room) for room in rooms], blocked_by_room=blocked,
            )
            result.assignments = {**fixed, **result.assignments}
            draft.report = self._report(result)
            response = {"schedule_id": draft.id, "status": draft.status, **draft.report}
            self.schedules.commit()
            return response
        except Exception:
            self.schedules.rollback()
            raise

    def conflicts(self, schedule_id):
        draft = self._get_draft(schedule_id)
        return {
            "schedule_id": draft.id,
            "status": draft.status,
            "unassigned_activity_ids": draft.report["unassigned_activity_ids"],
            "conflicts": draft.report["conflicts"],
        }

    def publish(self, schedule_id, actor_id, activity_participants=None):
        try:
            draft = self._get_draft(schedule_id, lock=True)
            if draft.report["conflicts"]:
                raise Conflict("Resolve the scheduling conflicts and generate a new draft before publishing.")
            if not self.schedules.claim_draft(schedule_id):
                raise Conflict("This schedule has already been published.")
            assignments = draft.report["assignments"]
            recipient_user_ids = self._resolve_recipient_user_ids(assignments, activity_participants)
            fixed = {item["activity_id"]: item["room_id"] for item in assignments}
            activities, _, _ = self._validate_assignments(fixed, draft.activity_snapshot)
            for activity_id, room_id in fixed.items():
                activities[activity_id].room_id = room_id
                activities[activity_id].status = "published"
            self.schedules.commit()
        except Exception:
            self.schedules.rollback()
            raise

        payload = {"schedule": {"id": schedule_id, "assignment_count": len(assignments)}}
        if recipient_user_ids:
            payload["recipient_user_ids"] = sorted(recipient_user_ids)
        get_event_publisher().publish(DomainEvent("SchedulePublished", actor_id, payload))
        return {"schedule_id": schedule_id, "status": "published", "assignment_count": len(assignments)}

    def _resolve_recipient_user_ids(self, assignments, activity_participants):
        if not activity_participants:
            return set()

        activity_ids = {assignment["activity_id"] for assignment in assignments}
        recipient_user_ids = {user_id for user_ids in activity_participants.values() for user_id in user_ids}
        errors = {}
        if activity_participants.keys() - activity_ids:
            errors["activity_participants.activity_id"] = "must refer to an activity assigned in this schedule"
        if recipient_user_ids and self.users.active_schedule_participant_ids(recipient_user_ids) != recipient_user_ids:
            errors["activity_participants.user_ids"] = "must refer to active teacher or student accounts"
        if errors:
            raise ValidationError(errors)
        return recipient_user_ids

    def _get_draft(self, schedule_id, *, lock=False):
        draft = self.schedules.get_draft(schedule_id, lock=lock)
        if draft is None:
            raise NotFound(f"Schedule {schedule_id} not found.")
        return draft

    def _validate_assignments(self, fixed, snapshot, candidates=()):
        # Match the booking transaction's room locks before checking for new overlaps.
        rooms = {room.id: _room_record(room) for room in candidates}
        for room_id in sorted(set(fixed.values())):
            room = self.bookings.lock_room(room_id)
            if room is None or not room.is_active:
                raise Conflict("A proposed room is no longer available. Generate a new draft.")
            rooms[room_id] = _room_record(room)

        activity_ids = [int(key) for key in snapshot]
        activities = self.schedules.draft_activities(activity_ids)
        by_id = {activity.id: activity for activity in activities}
        records = {activity.id: _activity_record(activity) for activity in activities}
        if {str(record.id): _snapshot(record) for record in records.values()} != snapshot:
            raise Conflict("The scheduled activities have changed. Generate a new draft.")

        blocked = self._blocked(list(rooms.values()), list(records.values()))
        for activity_id, room_id in fixed.items():
            record = records[activity_id]
            if not self.strategy.allocate([record], [rooms[room_id]], blocked_by_room=blocked).assignments:
                raise Conflict("A proposed room is no longer suitable or free. Generate a new draft.")
            blocked[room_id].append(record.interval)
        return by_id, records, blocked

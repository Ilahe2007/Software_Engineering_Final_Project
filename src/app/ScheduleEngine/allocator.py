"""Allocate rooms to activities with fixed times."""

from collections.abc import Collection, Iterable, Mapping, Set
from dataclasses import dataclass, field
from enum import StrEnum
from time import perf_counter
from typing import Protocol

from .constraints import (
    CapacityConstraint,
    EquipmentConstraint,
    RoomOccupancyConstraint,
    RoomTypeConstraint,
    TimeInterval,
)


@dataclass(frozen=True)
class Activity:
    id: int
    interval: TimeInterval
    expected_attendance: int
    required_room_type: str | None = None
    required_equipment: Set[str] = frozenset()


@dataclass(frozen=True)
class Room:
    id: int
    capacity: int
    room_type: str
    equipment: Set[str] = frozenset()


class RejectionReason(StrEnum):
    INSUFFICIENT_CAPACITY = "insufficient_capacity"
    ROOM_TYPE_MISMATCH = "room_type_mismatch"
    MISSING_EQUIPMENT = "missing_equipment"
    OCCUPIED = "occupied"


@dataclass(frozen=True)
class RoomRejection:
    room_id: int
    reasons: tuple[RejectionReason, ...]


@dataclass(frozen=True)
class AllocationConflict:
    """Explain an unassigned activity. An empty tuple means there were no candidate rooms."""

    activity_id: int
    room_rejections: tuple[RoomRejection, ...]


@dataclass
class AllocationResult:
    assignments: dict[int, int]
    unassigned_activity_ids: list[int]
    conflicts: list[AllocationConflict] = field(default_factory=list)
    runtime_seconds: float = field(default=0.0, compare=False)


class AllocationStrategy(Protocol):
    """Allocate fixed-time activities using unique IDs within each input."""

    def allocate(
        self,
        activities: Iterable[Activity],
        rooms: Iterable[Room],
        *,
        blocked_by_room: Mapping[int, Collection[TimeInterval]] | None = None,
    ) -> AllocationResult: ...


class GreedyAllocator:
    """Process activities by start time then ID, trying rooms by ascending ID."""

    def allocate(
        self,
        activities: Iterable[Activity],
        rooms: Iterable[Room],
        *,
        blocked_by_room: Mapping[int, Collection[TimeInterval]] | None = None,
    ) -> AllocationResult:
        started_at = perf_counter()
        ordered_activities = sorted(activities, key=lambda activity: (activity.interval.start, activity.id))
        ordered_rooms = sorted(rooms, key=lambda room: room.id)
        if len({activity.id for activity in ordered_activities}) != len(ordered_activities):
            raise ValueError("Activity IDs must be unique.")
        if len({room.id for room in ordered_rooms}) != len(ordered_rooms):
            raise ValueError("Room IDs must be unique.")

        occupied = {room_id: list(intervals) for room_id, intervals in (blocked_by_room or {}).items()}
        result = AllocationResult(assignments={}, unassigned_activity_ids=[])

        for activity in ordered_activities:
            room_rejections = []
            for room in ordered_rooms:
                reasons = self._rejection_reasons(activity, room, occupied)
                if not reasons:
                    result.assignments[activity.id] = room.id
                    occupied.setdefault(room.id, []).append(activity.interval)
                    break
                room_rejections.append(RoomRejection(room.id, reasons))
            else:
                result.unassigned_activity_ids.append(activity.id)
                result.conflicts.append(AllocationConflict(activity.id, tuple(room_rejections)))

        result.runtime_seconds = perf_counter() - started_at
        return result

    @staticmethod
    def _rejection_reasons(
        activity: Activity,
        room: Room,
        occupied: Mapping[int, Collection[TimeInterval]],
    ) -> tuple[RejectionReason, ...]:
        reasons = []
        if not CapacityConstraint.allows(room_capacity=room.capacity, expected_attendance=activity.expected_attendance):
            reasons.append(RejectionReason.INSUFFICIENT_CAPACITY)
        if not RoomTypeConstraint.allows(room_type=room.room_type, required_room_type=activity.required_room_type):
            reasons.append(RejectionReason.ROOM_TYPE_MISMATCH)
        if not EquipmentConstraint.allows(
            room_equipment=room.equipment,
            required_equipment=activity.required_equipment,
        ):
            reasons.append(RejectionReason.MISSING_EQUIPMENT)
        if not RoomOccupancyConstraint.allows(
            room_id=room.id,
            activity_interval=activity.interval,
            blocked_by_room=occupied,
        ):
            reasons.append(RejectionReason.OCCUPIED)
        return tuple(reasons)

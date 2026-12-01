"""Allocate rooms to activities with fixed times."""

from collections.abc import Collection, Iterable, Mapping, Set
from dataclasses import dataclass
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


@dataclass
class AllocationResult:
    assignments: dict[int, int]
    unassigned_activity_ids: list[int]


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
        ordered_activities = sorted(activities, key=lambda activity: (activity.interval.start, activity.id))
        ordered_rooms = sorted(rooms, key=lambda room: room.id)
        if len({activity.id for activity in ordered_activities}) != len(ordered_activities):
            raise ValueError("Activity IDs must be unique.")
        if len({room.id for room in ordered_rooms}) != len(ordered_rooms):
            raise ValueError("Room IDs must be unique.")

        occupied = {room_id: list(intervals) for room_id, intervals in (blocked_by_room or {}).items()}
        result = AllocationResult(assignments={}, unassigned_activity_ids=[])

        for activity in ordered_activities:
            for room in ordered_rooms:
                if self._allows(activity, room, occupied):
                    result.assignments[activity.id] = room.id
                    occupied.setdefault(room.id, []).append(activity.interval)
                    break
            else:
                result.unassigned_activity_ids.append(activity.id)

        return result

    @staticmethod
    def _allows(activity: Activity, room: Room, occupied: Mapping[int, Collection[TimeInterval]]) -> bool:
        return (
            CapacityConstraint.allows(room_capacity=room.capacity, expected_attendance=activity.expected_attendance)
            and RoomTypeConstraint.allows(room_type=room.room_type, required_room_type=activity.required_room_type)
            and EquipmentConstraint.allows(
                room_equipment=room.equipment,
                required_equipment=activity.required_equipment,
            )
            and RoomOccupancyConstraint.allows(
                room_id=room.id,
                activity_interval=activity.interval,
                blocked_by_room=occupied,
            )
        )

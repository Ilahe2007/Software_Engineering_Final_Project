from datetime import datetime
from itertools import permutations

import pytest

from app.ScheduleEngine import allocator as allocator_module
from app.ScheduleEngine.allocator import (
    Activity,
    AllocationConflict,
    AllocationResult,
    AllocationStrategy,
    GreedyAllocator,
    RejectionReason,
    Room,
    RoomRejection,
)
from app.ScheduleEngine.constraints import TimeInterval


def _interval(start_hour, end_hour):
    return TimeInterval(datetime(2026, 12, 1, start_hour), datetime(2026, 12, 1, end_hour))


def test_allocator_uses_first_suitable_room():
    activity = Activity(1, _interval(10, 11), 30, "lab", {"computers", "projector"})
    rooms = [
        Room(1, 29, "lab", {"computers", "projector"}),
        Room(2, 30, "classroom", {"computers", "projector"}),
        Room(3, 30, "lab", {"computers"}),
        Room(4, 30, "lab", {"computers", "projector", "whiteboard"}),
        Room(5, 40, "lab", {"computers", "projector"}),
    ]
    allocator: AllocationStrategy = GreedyAllocator()

    assert allocator.allocate([activity], rooms) == AllocationResult({1: 4}, [])
    assert allocator.allocate([activity], rooms[:3]) == AllocationResult(
        {},
        [1],
        conflicts=[AllocationConflict(1, (
            RoomRejection(1, (RejectionReason.INSUFFICIENT_CAPACITY,)),
            RoomRejection(2, (RejectionReason.ROOM_TYPE_MISMATCH,)),
            RoomRejection(3, (RejectionReason.MISSING_EQUIPMENT,)),
        ))],
    )


@pytest.mark.parametrize("rooms", [[], [Room(1, 30, "lab")]])
def test_allocator_handles_no_activities(rooms):
    assert GreedyAllocator().allocate([], rooms) == AllocationResult({}, [])


def test_allocator_handles_no_rooms():
    activities = [Activity(1, _interval(11, 12), 20), Activity(2, _interval(10, 11), 20)]

    assert GreedyAllocator().allocate(activities, []) == AllocationResult(
        {}, [2, 1], conflicts=[AllocationConflict(2, ()), AllocationConflict(1, ())],
    )


def test_allocator_skips_blocked_rooms_without_changing_input_blocks():
    interval = _interval(10, 11)
    activity = Activity(1, interval, 20)
    rooms = [Room(1, 30, "lab"), Room(2, 30, "lab")]
    blocked = {1: [interval], 2: [_interval(9, 10)]}
    allocator = GreedyAllocator()

    assert allocator.allocate([activity], rooms, blocked_by_room=blocked) == AllocationResult({1: 2}, [])
    assert blocked == {1: [interval], 2: [_interval(9, 10)]}
    assert allocator.allocate([activity], rooms[:1], blocked_by_room=blocked) == AllocationResult(
        {}, [1], conflicts=[AllocationConflict(1, (RoomRejection(1, (RejectionReason.OCCUPIED,)),))],
    )


def test_allocator_order_is_independent_of_input_order():
    activities = [
        Activity(1, _interval(11, 12), 20),
        Activity(2, _interval(10, 12), 20),
        Activity(3, _interval(10, 12), 20),
    ]
    rooms = [Room(10, 30, "lab"), Room(20, 30, "lab")]
    allocator = GreedyAllocator()

    for activity_order in permutations(activities):
        for room_order in permutations(rooms):
            result = allocator.allocate(iter(activity_order), iter(room_order))
            assert list(result.assignments.items()) == [(2, 10), (3, 20)]
            assert result.unassigned_activity_ids == [1]
            assert result.conflicts == [AllocationConflict(1, (
                RoomRejection(10, (RejectionReason.OCCUPIED,)),
                RoomRejection(20, (RejectionReason.OCCUPIED,)),
            ))]


def test_allocator_reserves_intervals_in_the_same_run_and_allows_back_to_back_use():
    activities = [
        Activity(1, _interval(10, 12), 20),
        Activity(2, _interval(11, 13), 20),
        Activity(3, _interval(12, 13), 20),
    ]
    rooms = [Room(1, 30, "lab")]
    allocator = GreedyAllocator()

    assert allocator.allocate(activities, rooms) == AllocationResult(
        {1: 1, 3: 1}, [2], conflicts=[AllocationConflict(2, (RoomRejection(1, (RejectionReason.OCCUPIED,)),))],
    )
    assert allocator.allocate(activities[1:2], rooms) == AllocationResult({2: 1}, [])


def test_allocator_reports_all_reasons_for_a_rejected_room():
    interval = _interval(10, 11)
    activity = Activity(1, interval, 30, "lab", {"projector"})
    room = Room(1, 10, "classroom")

    result = GreedyAllocator().allocate([activity], [room], blocked_by_room={1: [interval]})

    assert result.conflicts[0].room_rejections[0].reasons == (
        RejectionReason.INSUFFICIENT_CAPACITY,
        RejectionReason.ROOM_TYPE_MISMATCH,
        RejectionReason.MISSING_EQUIPMENT,
        RejectionReason.OCCUPIED,
    )


def test_allocator_reports_elapsed_seconds(monkeypatch):
    readings = iter([10.0, 10.25])
    monkeypatch.setattr(allocator_module, "perf_counter", lambda: next(readings))

    result = GreedyAllocator().allocate([], [])

    assert result.runtime_seconds == 0.25


@pytest.mark.parametrize("duplicate_input", ["Activity", "Room"])
def test_allocator_rejects_duplicate_ids(duplicate_input):
    activity = Activity(1, _interval(10, 11), 20)
    room = Room(1, 30, "lab")
    activities = [activity, activity] if duplicate_input == "Activity" else [activity]
    rooms = [room, room] if duplicate_input == "Room" else [room]

    with pytest.raises(ValueError, match=f"{duplicate_input} IDs must be unique"):
        GreedyAllocator().allocate(activities, rooms)

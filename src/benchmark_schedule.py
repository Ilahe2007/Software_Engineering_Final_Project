"""Measure the greedy Schedule Engine on seeded academic schedules."""

import argparse
from datetime import datetime, timedelta
from random import Random
from statistics import median

from app.ScheduleEngine.allocator import Activity, GreedyAllocator, Room
from app.ScheduleEngine.constraints import TimeInterval

CASES = ((100, 20), (200, 35), (300, 50))
TARGET_SECONDS = 2.0


def build_dataset(activity_count, room_count, seed):
    rng = Random(seed)
    first_start = datetime(2026, 9, 7, 9)
    starts = [first_start + timedelta(days=day, minutes=90 * slot) for day in range(2) for slot in range(4)]
    rooms = []
    blocked_by_room = {}
    for room_id in range(1, room_count + 1):
        if room_id % 5 == 0:
            room = Room(room_id, rng.choice((24, 32, 40)), "lab", frozenset({"projector", "computers"}))
        else:
            room = Room(room_id, rng.choice((35, 60, 100, 150)), "lecture_hall", frozenset({"projector"}))
        rooms.append(room)
        if rng.random() < 0.3:
            start = rng.choice(starts)
            blocked_by_room[room_id] = [TimeInterval(start, start + timedelta(minutes=60))]

    activities = []
    for activity_id in range(1, activity_count + 1):
        start = rng.choice(starts)
        interval = TimeInterval(start, start + timedelta(minutes=rng.choice((60, 90))))
        if rng.random() < 0.3:
            activity = Activity(activity_id, interval, rng.randint(15, 45), "lab", frozenset({"computers"}))
        else:
            activity = Activity(activity_id, interval, rng.randint(20, 140), "lecture_hall", frozenset({"projector"}))
        activities.append(activity)

    return activities, rooms, blocked_by_room


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42, help="dataset seed (default: 42)")
    parser.add_argument("--repeats", type=int, default=5, help="runs per dataset (default: 5)")
    args = parser.parse_args(argv)
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")

    allocator = GreedyAllocator()
    print(f"Greedy allocator | seed={args.seed} | runs per dataset={args.repeats} | target < {TARGET_SECONDS:.1f}s")
    print("Activities  Rooms  Assigned  Unassigned  Median (s)  Max (s)  Target")
    for activity_count, room_count in CASES:
        activities, rooms, blocked_by_room = build_dataset(activity_count, room_count, args.seed)
        durations = []
        for _ in range(args.repeats):
            result = allocator.allocate(activities, rooms, blocked_by_room=blocked_by_room)
            durations.append(result.runtime_seconds)
        slowest = max(durations)
        target = "met" if slowest < TARGET_SECONDS else "missed"
        print(
            f"{activity_count:>10}  {room_count:>5}  {len(result.assignments):>8}  "
            f"{len(result.unassigned_activity_ids):>10}  {median(durations):>10.6f}  {slowest:>7.6f}  {target}"
        )


if __name__ == "__main__":
    main()

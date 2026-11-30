"""Time slot helpers. Pure Python, no Flask and no database, so they are easy to unit test.

Every time range is half-open: [start, end). A lecture 10:00-12:00 and a
booking 12:00-13:00 do NOT overlap. All datetimes are naive local university time.
"""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BusySlot:
    """A period when a room is taken, from any source (lecture, exam, booking...)."""

    room_id: int
    start: datetime
    end: datetime
    kind: str
    title: str = ""

    def overlaps(self, start, end):
        return self.start < end and self.end > start

    def to_dict(self):
        return {
            "start": self.start.isoformat(timespec="minutes"),
            "end": self.end.isoformat(timespec="minutes"),
            "kind": self.kind,
            "title": self.title,
        }


def merge_ranges(ranges):
    """Join overlapping or touching (start, end) ranges. Returns them sorted."""
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def free_ranges(busy, window_start, window_end):
    """The gaps inside [window_start, window_end) that no busy range covers."""
    clipped = [
        (max(start, window_start), min(end, window_end))
        for start, end in busy
        if start < window_end and end > window_start
    ]
    gaps = []
    cursor = window_start
    for start, end in merge_ranges(clipped):
        if start > cursor:
            gaps.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < window_end:
        gaps.append((cursor, window_end))
    return gaps

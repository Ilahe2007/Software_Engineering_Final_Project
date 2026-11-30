from datetime import datetime

from app.availability.slots import BusySlot, free_ranges, merge_ranges


def at(hour, minute=0, day=1):
    return datetime(2026, 12, day, hour, minute)


class TestSlotHelpers:
    def test_merge_overlapping_and_touching(self):
        ranges = [(at(13), at(14)), (at(9), at(11)), (at(10), at(12)), (at(12), at(12, 30))]
        assert merge_ranges(ranges) == [(at(9), at(12, 30)), (at(13), at(14))]

    def test_free_ranges_in_window(self):
        busy = [(at(7), at(9)), (at(12), at(13)), (at(19), at(22))]
        assert free_ranges(busy, at(8), at(20)) == [(at(9), at(12)), (at(13), at(19))]

    def test_whole_day_free(self):
        assert free_ranges([], at(8), at(20)) == [(at(8), at(20))]

    def test_back_to_back_slots_do_not_overlap(self):
        slot = BusySlot(1, at(10), at(12), "lecture")
        assert not slot.overlaps(at(12), at(13))
        assert slot.overlaps(at(11, 59), at(13))

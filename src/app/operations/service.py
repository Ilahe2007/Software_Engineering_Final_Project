"""Calculate room utilization from the same sources as public availability."""
from ..availability.service import get_availability_service
from ..availability.slots import free_ranges


def room_utilization(day):
    start, end, timelines = get_availability_service().day_timelines(day)
    opening_seconds = (end - start).total_seconds()
    rooms = []
    for room, slots in timelines:
        free = free_ranges(((slot.start, slot.end) for slot in slots), start, end)
        free_seconds = sum((finish - begin).total_seconds() for begin, finish in free)
        busy_seconds = opening_seconds - free_seconds
        rooms.append({
            "room_id": room.id,
            "room_code": room.code,
            "busy_minutes": round(busy_seconds / 60, 2),
            "free_minutes": round(free_seconds / 60, 2),
            "utilization_percent": round(100 * busy_seconds / opening_seconds, 2) if opening_seconds else 0.0,
        })

    return {
        "date": day.isoformat(),
        "start": start.isoformat(timespec="minutes"),
        "end": end.isoformat(timespec="minutes"),
        "opening_minutes": opening_seconds / 60,
        "count": len(rooms),
        "rooms": rooms,
    }

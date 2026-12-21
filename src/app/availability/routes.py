from datetime import date, datetime

from flask import abort, jsonify, request

from ..errors import ValidationError
from ..filters import parse_room_filters
from ..repositories import RoomRepository
from . import bp
from .service import OutsideOpeningHours, get_availability_service


def _parse_date(raw):
    try:
        return date.fromisoformat(raw)
    except (TypeError, ValueError):
        raise ValidationError({"date": "must look like 2026-12-01"})


def _parse_datetime(raw, field):
    try:
        value = datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        raise ValidationError({field: "must look like 2026-12-01T10:00"})
    if value.tzinfo is not None:
        raise ValidationError({field: "must be local university time without a timezone, e.g. 2026-12-01T10:00"})
    return value


@bp.get("/availability")
def availability():
    """Room availability. Use either `date` (whole day) or `start` + `end` (one time window).
    ---
    tags: [Availability]
    parameters:
      - {name: date, in: query, type: string, description: "e.g. 2026-12-01. Returns busy and free times of every room that day."}
      - {name: start, in: query, type: string, description: "e.g. 2026-12-01T10:00. With end: returns only rooms free for the whole window."}
      - {name: end, in: query, type: string, description: "e.g. 2026-12-01T12:00"}
      - {name: building, in: query, type: string}
      - {name: min_capacity, in: query, type: integer}
      - {name: room_type, in: query, type: string}
      - {name: equipment, in: query, type: string, description: "Comma separated"}
      - {name: match, in: query, type: string, default: and, description: "and, or, or one comma-separated operator per gap in building, capacity, type, equipment order. OR groups alternatives. Date and time always apply."}
    responses:
      200: {description: Availability.}
      400: {description: Missing or invalid parameters.}
    """
    filters = parse_room_filters(request.args)
    service = get_availability_service()
    args = request.args

    if "start" in args or "end" in args:
        start = _parse_datetime(args.get("start"), "start")
        end = _parse_datetime(args.get("end"), "end")
        try:
            rooms = service.free_rooms(start, end, **filters)
        except OutsideOpeningHours as err:
            raise ValidationError({"time": str(err)})
        return jsonify(
            start=start.isoformat(timespec="minutes"),
            end=end.isoformat(timespec="minutes"),
            count=len(rooms),
            free_rooms=[room.to_dict() for room in rooms],
        )

    if "date" in args:
        day = _parse_date(args.get("date"))
        return jsonify(date=day.isoformat(), rooms=service.day_view(day, **filters))

    raise ValidationError({"query": "give either date, or start and end"})


@bp.get("/rooms/<int:room_id>/availability")
def room_availability(room_id):
    """Busy and free times of one room on one day.
    ---
    tags: [Availability]
    parameters:
      - {name: room_id, in: path, type: integer, required: true}
      - {name: date, in: query, type: string, required: true, description: "e.g. 2026-12-01"}
    responses:
      200: {description: The room's day.}
      404: {description: No room with this id.}
    """
    room = RoomRepository().get(room_id)
    if room is None or not room.is_active:
        abort(404, f"Room {room_id} not found.")
    day = _parse_date(request.args.get("date"))
    return jsonify(date=day.isoformat(), **get_availability_service().room_day(room, day))

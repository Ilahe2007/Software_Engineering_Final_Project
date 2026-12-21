"""Reads the room filters from the query string. Shared by /rooms and /availability."""
from .errors import ValidationError


def parse_room_filters(args):
    """?building=B&min_capacity=30&room_type=lab&equipment=projector,computers"""
    match = args.get("match", "and").lower()
    filters = {
        "match": match,
        "building": (args.get("building") or "").strip() or None,
        "room_type": (args.get("room_type") or "").strip() or None,
        "min_capacity": None,
        "equipment": [],
    }

    raw_capacity = args.get("min_capacity")
    if raw_capacity:
        try:
            filters["min_capacity"] = int(raw_capacity)
        except ValueError:
            raise ValidationError({"min_capacity": "must be a whole number"})

    raw_equipment = args.get("equipment")
    if raw_equipment:
        filters["equipment"] = [item.strip() for item in raw_equipment.split(",") if item.strip()]

    operators = match.split(",")
    count = sum(filters[key] is not None for key in ("building", "min_capacity", "room_type"))
    count += len(filters["equipment"])
    if len(operators) not in (1, count - 1) or not set(operators) <= {"and", "or"}:
        raise ValidationError({"match": "Use AND or OR between each pair of requirements."})
    return filters

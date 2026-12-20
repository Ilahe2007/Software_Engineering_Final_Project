"""Validate inputs to the schedule admin endpoints."""

from ..errors import ValidationError


def _is_valid_id(value):
    return type(value) is int and 1 <= value <= 2_147_483_647


def validate_schedule_id(schedule_id):
    if not _is_valid_id(schedule_id):
        raise ValidationError({"schedule_id": "must be a positive integer"})
    return schedule_id


def validate_room_change(body):
    if not isinstance(body, dict) or not _is_valid_id(body.get("room_id")):
        raise ValidationError({"room_id": "must be a positive integer"})
    return body["room_id"]


def validate_publish_body(body):
    body = body if isinstance(body, dict) else {}
    errors = {}
    schedule_id = body.get("schedule_id")
    if not _is_valid_id(schedule_id):
        errors["schedule_id"] = "must be a positive integer"

    participants = body.get("activity_participants", [])
    activity_participants = {}
    if not isinstance(participants, list):
        errors["activity_participants"] = "must be a list of entries with an activity_id and user_ids"
    else:
        for index, entry in enumerate(participants):
            field = f"activity_participants[{index}]"
            if not isinstance(entry, dict):
                errors[field] = "must be an object with an activity_id and user_ids"
                continue
            activity_id = entry.get("activity_id")
            user_ids = entry.get("user_ids")
            valid_activity_id = _is_valid_id(activity_id)
            valid_user_ids = isinstance(user_ids, list) and all(_is_valid_id(user_id) for user_id in user_ids)
            if not valid_activity_id:
                errors[f"{field}.activity_id"] = "must be a positive integer"
            if not valid_user_ids:
                errors[f"{field}.user_ids"] = "must be a list of positive integers"
            if valid_activity_id and valid_user_ids:
                activity_participants.setdefault(activity_id, set()).update(user_ids)

    if errors:
        raise ValidationError(errors)
    return schedule_id, activity_participants

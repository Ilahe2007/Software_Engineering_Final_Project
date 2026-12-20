"""Admin endpoints for academic schedule generation and publication."""

from flask import Blueprint, jsonify, request

from ..auth.decorators import current_user, role_required
from .service import ScheduleService
from .validators import validate_publish_body, validate_room_change, validate_schedule_id

bp = Blueprint("admin_schedule", __name__)


@bp.post("/generate")
@role_required("admin")
def generate():
    """Generate a stored draft from all current draft activities.
    ---
    tags: [Schedule (admin)]
    security: [{Bearer: []}]
    responses:
      201: {description: Draft ID, assignments, conflicts and runtime.}
      409: {description: No draft activities to schedule.}
    """
    return jsonify(ScheduleService().generate()), 201


@bp.get("/conflicts")
@role_required("admin")
def conflicts():
    """Read the conflicts stored for a schedule.
    ---
    tags: [Schedule (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: schedule_id, in: query, type: integer, required: true}
    responses:
      200: {description: Unassigned activity IDs and per-room rejection reasons.}
      400: {description: A positive schedule ID is required.}
      404: {description: Schedule does not exist.}
    """
    schedule_id = request.args.get("schedule_id", type=int)
    return jsonify(ScheduleService().conflicts(validate_schedule_id(schedule_id)))


@bp.patch("/<int:schedule_id>/assignments/<int:activity_id>")
@role_required("admin")
def reassign(schedule_id, activity_id):
    """Move a draft activity to a suitable, available room and retry unassigned activities.
    ---
    tags: [Schedule (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: schedule_id, in: path, type: integer, required: true}
      - {name: activity_id, in: path, type: integer, required: true}
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [room_id]
          properties:
            room_id: {type: integer, minimum: 1}
    responses:
      200: {description: Updated draft and remaining conflicts.}
      400: {description: Invalid room ID.}
      403: {description: Administrator access required.}
      404: {description: Schedule or draft activity not found.}
      409: {description: Published or stale draft, unsuitable room or overlap.}
    """
    room_id = validate_room_change(request.get_json(silent=True))
    return jsonify(ScheduleService().reassign(schedule_id, activity_id, room_id))


@bp.post("/publish")
@role_required("admin")
def publish():
    """Publish a complete schedule after checking it against current data.
    ---
    tags: [Schedule (admin)]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [schedule_id]
          properties:
            schedule_id: {type: integer, minimum: 1}
            activity_participants:
              type: array
              description: Affected teacher and student account IDs for activities in this draft.
              items:
                type: object
                required: [activity_id, user_ids]
                properties:
                  activity_id: {type: integer, minimum: 1}
                  user_ids:
                    type: array
                    items: {type: integer, minimum: 1}
    responses:
      200: {description: Published schedule ID and assignment count.}
      400: {description: Invalid schedule ID or activity participants.}
      404: {description: Schedule does not exist.}
      409: {description: The schedule has conflicts, is stale, or was already published.}
    """
    schedule_id, activity_participants = validate_publish_body(request.get_json(silent=True))
    return jsonify(ScheduleService().publish(schedule_id, current_user().id, activity_participants))

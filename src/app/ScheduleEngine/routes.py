"""Admin endpoints for academic schedule generation and publication."""

from flask import Blueprint, jsonify, request

from ..auth.decorators import current_user, role_required
from ..errors import ValidationError
from .service import ScheduleService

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
    return jsonify(ScheduleService().conflicts(_validate_id(schedule_id)))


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
    responses:
      200: {description: Published schedule ID and assignment count.}
      400: {description: A positive schedule ID is required.}
      404: {description: Schedule does not exist.}
      409: {description: The schedule has conflicts, is stale, or was already published.}
    """
    body = request.get_json(silent=True)
    schedule_id = body.get("schedule_id") if isinstance(body, dict) else None
    return jsonify(ScheduleService().publish(_validate_id(schedule_id), current_user().id))


def _validate_id(schedule_id):
    if type(schedule_id) is not int or not 1 <= schedule_id <= 2_147_483_647:
        raise ValidationError({"schedule_id": "must be a positive integer"})
    return schedule_id

"""Admin endpoints for synchronizing and inspecting academic activities."""
from datetime import datetime
from pathlib import Path

from flask import Blueprint, abort, jsonify, request

from ..auth.decorators import role_required
from ..errors import ValidationError
from ..models.activity import ACTIVITY_KINDS, ACTIVITY_STATUSES
from ..repositories import ActivityRepository
from .adapters import CsvActivityAdapter, JsonActivityAdapter, get_adapter
from .service import SyncService

bp = Blueprint("admin_imports", __name__)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {".csv": "csv", ".json": "json"}
_TRUE_VALUES = frozenset({"true", "1", "yes"})
_FALSE_VALUES = frozenset({"false", "0", "no"})


def _decode_bytes(raw_bytes):
    if not raw_bytes:
        raise ValidationError({"file": "must not be empty"})
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise ValidationError({"file": f"must be at most {limit_mb} MB"})
    try:
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError({"file": "must be valid UTF-8 text"}) from exc


def _build_provider_from_request():
    if "file" in request.files or request.mimetype == "multipart/form-data":
        uploaded = request.files.get("file")
        if uploaded is None or not uploaded.filename:
            raise ValidationError({"file": "is required"})

        fmt = request.form.get("format")
        if not fmt:
            suffix = Path(uploaded.filename).suffix.lower()
            fmt = ALLOWED_EXTENSIONS.get(suffix)
            if not fmt:
                raise ValidationError({"file": "must be a .csv or .json file"})

        text = _decode_bytes(uploaded.stream.read(MAX_UPLOAD_BYTES + 1))
        return get_adapter(fmt, text)

    if request.mimetype == "text/csv":
        text = _decode_bytes(request.get_data())
        return CsvActivityAdapter(text)

    if request.is_json:
        body = request.get_json(silent=True)
        if body is None:
            raise ValidationError({"body": "must be valid JSON"})
        if isinstance(body, dict) and "content" in body:
            return get_adapter(body.get("format", "csv"), body["content"])
        return JsonActivityAdapter(body)

    raise ValidationError(
        {"file": "send a multipart CSV/JSON file upload or a JSON payload"}
    )


def _parse_query_datetime(raw_value):
    try:
        parsed = datetime.fromisoformat(raw_value.strip())
    except ValueError:
        return None, "must be a valid ISO-8601 datetime (e.g. 2027-02-15T09:00)"
    if parsed.tzinfo is not None:
        return None, "must be local time without a timezone"
    return parsed, None


def _parse_activity_filters(args):
    errors = {}
    filters = {}

    raw_kind = args.get("kind", "").strip()
    if raw_kind:
        lowered = raw_kind.lower()
        if lowered not in ACTIVITY_KINDS:
            errors["kind"] = f"must be one of: {', '.join(ACTIVITY_KINDS)}"
        else:
            filters["kind"] = lowered

    raw_status = args.get("status", "").strip()
    if raw_status:
        lowered = raw_status.lower()
        if lowered not in ACTIVITY_STATUSES:
            errors["status"] = f"must be one of: {', '.join(ACTIVITY_STATUSES)}"
        else:
            filters["status"] = lowered

    raw_source = args.get("source", "").strip()
    if raw_source:
        filters["source"] = raw_source

    raw_course = args.get("course_code", "").strip()
    if raw_course:
        filters["course_code"] = raw_course

    raw_room_id = args.get("room_id", "").strip()
    if raw_room_id:
        try:
            room_id = int(raw_room_id)
        except ValueError:
            errors["room_id"] = "must be a positive integer"
        else:
            if room_id <= 0:
                errors["room_id"] = "must be a positive integer"
            else:
                filters["room_id"] = room_id

    raw_unassigned = args.get("unassigned", "").strip().lower()
    if raw_unassigned:
        if raw_unassigned in _TRUE_VALUES:
            filters["unassigned_only"] = True
        elif raw_unassigned in _FALSE_VALUES:
            filters["unassigned_only"] = False
        else:
            errors["unassigned"] = "must be 'true' or 'false'"

    raw_start = args.get("start", "").strip()
    if raw_start:
        start_dt, err = _parse_query_datetime(raw_start)
        if err:
            errors["start"] = err
        else:
            filters["start"] = start_dt

    raw_end = args.get("end", "").strip()
    if raw_end:
        end_dt, err = _parse_query_datetime(raw_end)
        if err:
            errors["end"] = err
        else:
            filters["end"] = end_dt

    if "start" in filters and "end" in filters and filters["end"] <= filters["start"]:
        errors["end"] = "must be after start"

    if errors:
        raise ValidationError(errors)
    return filters


@bp.post("/sync")
@role_required("admin")
def sync_activities():
    """Import or update academic activities from a CSV/JSON file or JSON payload.
    ---
    tags: [Import (admin)]
    security: [{Bearer: []}]
    consumes:
      - multipart/form-data
      - application/json
      - text/csv
    parameters:
      - name: file
        in: formData
        type: file
        required: false
        description: CSV or JSON file containing academic activities.
      - name: format
        in: formData
        type: string
        enum: [csv, json]
        required: false
        description: Optional format override when uploading a file.
      - name: body
        in: body
        required: false
        schema:
          type: object
          properties:
            activities:
              type: array
              items:
                type: object
    responses:
      200: {description: Sync summary with created/updated/failed counts and row errors.}
      400: {description: Missing or invalid file, format, or payload.}
      401: {description: Missing or invalid authentication token.}
      403: {description: Admin role required.}
    """
    provider = _build_provider_from_request()
    result = SyncService().sync(provider)
    return jsonify(result.to_dict()), 200


@bp.get("/activities")
@role_required("admin")
def list_activities():
    """List imported academic activities with optional filters.
    ---
    tags: [Import (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: kind, in: query, type: string, enum: [lecture, tutorial, exam, meeting]}
      - {name: status, in: query, type: string, enum: [draft, scheduled, published]}
      - {name: source, in: query, type: string}
      - {name: course_code, in: query, type: string}
      - {name: room_id, in: query, type: integer}
      - {name: unassigned, in: query, type: boolean}
      - {name: start, in: query, type: string, description: Naive ISO-8601 window start.}
      - {name: end, in: query, type: string, description: Naive ISO-8601 window end.}
    responses:
      200: {description: Matching academic activities and total count.}
      400: {description: Invalid filter parameter.}
      401: {description: Missing or invalid authentication token.}
      403: {description: Admin role required.}
    """
    filters = _parse_activity_filters(request.args)
    items = ActivityRepository().list_activities(**filters)
    return jsonify(activities=[item.to_dict() for item in items], total=len(items)), 200


@bp.get("/activities/<int:activity_id>")
@role_required("admin")
def get_activity(activity_id):
    """Fetch a single academic activity by its ID.
    ---
    tags: [Import (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: activity_id, in: path, type: integer, required: true}
    responses:
      200: {description: Activity details.}
      401: {description: Missing or invalid authentication token.}
      403: {description: Admin role required.}
      404: {description: Activity does not exist.}
    """
    activity = ActivityRepository().get(activity_id)
    if activity is None:
        abort(404, description="Activity not found.")
    return jsonify(activity.to_dict()), 200

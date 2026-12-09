"""Admin endpoints for synchronizing external university timetable data."""
from pathlib import Path

from flask import Blueprint, jsonify, request

from ..auth.decorators import role_required
from ..errors import ValidationError
from .adapters import CsvActivityAdapter, JsonActivityAdapter, get_adapter
from .service import SyncService

bp = Blueprint("admin_imports", __name__)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {".csv": "csv", ".json": "json"}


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

"""List personal notifications and expose admin operations data."""
from flask import jsonify, request

from ..auth.decorators import current_user, login_required, role_required
from ..repositories.event_record_repository import EventRecordRepository
from . import bp
from .service import room_utilization
from .validators import parse_page, parse_stats_date


def _notification_response(row):
    notification = dict(row)
    notification["occurred_at"] = f"{row['occurred_at'].isoformat()}Z"
    # Keep the existing booking response shape and expose schedule_id for schedule events.
    if row["schedule_id"] is None:
        del notification["schedule_id"]
    else:
        del notification["booking_id"]
    return notification


@bp.get("/notifications/me")
@login_required
def my_notifications():
    """List my booking and schedule notifications, newest first.
    ---
    tags: [Notifications]
    security: [{Bearer: []}]
    parameters:
      - {name: limit, in: query, type: integer, minimum: 1, maximum: 100, default: 50}
      - {name: offset, in: query, type: integer, minimum: 0, default: 0}
    responses:
      200: {description: A page of the authenticated user's notifications.}
      400: {description: Invalid pagination.}
      401: {description: Log in first.}
    """
    limit, offset = parse_page(request.args)
    items = EventRecordRepository().notifications_for_user(current_user().id, limit, offset)
    notifications = [_notification_response(item) for item in items]
    return jsonify(count=len(notifications), limit=limit, offset=offset, notifications=notifications)


@bp.get("/admin/audit-log")
@role_required("admin")
def audit_log():
    """List persisted booking and schedule events, newest first.
    ---
    tags: [Operations (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: limit, in: query, type: integer, minimum: 1, maximum: 100, default: 50}
      - {name: offset, in: query, type: integer, minimum: 0, default: 0}
    responses:
      200: {description: A page of audit records.}
      400: {description: Invalid pagination.}
      401: {description: Log in first.}
      403: {description: Admin access required.}
    """
    limit, offset = parse_page(request.args)
    items = EventRecordRepository().audit_log(limit, offset)
    return jsonify(count=len(items), limit=limit, offset=offset, records=[item.to_dict() for item in items])


@bp.get("/admin/stats")
@role_required("admin")
def stats():
    """Report booked and free time for each active room during opening hours.
    ---
    tags: [Operations (admin)]
    security: [{Bearer: []}]
    parameters:
      - {name: date, in: query, type: string, format: date, description: "Defaults to the server's current date."}
    responses:
      200: {description: Room utilization for the requested date.}
      400: {description: Invalid date.}
      401: {description: Log in first.}
      403: {description: Admin access required.}
    """
    return jsonify(room_utilization(parse_stats_date(request.args)))

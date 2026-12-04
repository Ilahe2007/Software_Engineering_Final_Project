"""Validate operations API query parameters."""
from datetime import date

from ..errors import ValidationError

PAGE_SIZE = 50
MAX_PAGE_SIZE = 100
MAX_OFFSET = 2_147_483_647


def parse_page(args):
    errors = {}
    try:
        limit = int(args.get("limit", PAGE_SIZE))
        if not 1 <= limit <= MAX_PAGE_SIZE:
            raise ValueError
    except ValueError:
        errors["limit"] = f"must be a whole number from 1 to {MAX_PAGE_SIZE}"
    try:
        offset = int(args.get("offset", 0))
        if not 0 <= offset <= MAX_OFFSET:
            raise ValueError
    except ValueError:
        errors["offset"] = f"must be a whole number from 0 to {MAX_OFFSET}"
    if errors:
        raise ValidationError(errors)
    return limit, offset


def parse_stats_date(args):
    raw = args.get("date")
    if raw is None:
        return date.today()
    try:
        day = date.fromisoformat(raw)
        if day.isoformat() != raw:
            raise ValueError
    except ValueError:
        raise ValidationError({"date": "must look like 2026-12-01"})
    return day

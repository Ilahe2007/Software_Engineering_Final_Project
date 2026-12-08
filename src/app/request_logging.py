import json
import logging
from time import perf_counter
from uuid import uuid4

from flask import g, request


def register_request_logging(app):
    logger = app.logger.getChild("requests")
    logger.setLevel(logging.INFO)

    @app.before_request
    def start_request():
        g.request_id = uuid4().hex
        g.request_started = perf_counter()

    @app.after_request
    def log_response(response):
        response.headers["X-Request-ID"] = g.request_id
        logger.info(json.dumps({
            "request_id": g.request_id,
            "method": request.method,
            "route": request.url_rule.rule if request.url_rule else "<unmatched>",
            "status": response.status_code,
            "duration_ms": round((perf_counter() - g.request_started) * 1000, 2),
        }))
        return response

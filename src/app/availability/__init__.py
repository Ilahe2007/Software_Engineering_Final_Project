from flask import Blueprint

bp = Blueprint("availability", __name__)

from . import routes  # noqa: E402,F401

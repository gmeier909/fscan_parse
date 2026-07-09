from flask import Blueprint

bp = Blueprint("auth", __name__)

from fscan_parse.auth import routes  # noqa: E402,F401

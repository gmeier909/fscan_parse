from flask import Blueprint

bp = Blueprint("admin", __name__)

from fscan_parse.admin import routes  # noqa: E402,F401

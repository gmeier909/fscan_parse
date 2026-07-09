from flask import Blueprint

bp = Blueprint("projects", __name__)

from fscan_parse.projects import routes  # noqa: E402,F401

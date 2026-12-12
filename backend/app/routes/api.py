"""Blueprint API v1 : authentification, contrôle CSRF et enregistrement des routes."""
from flask import Blueprint, request, session

from ..services.permissions import load_current_user
from ..utils.errors import ApiError
from ..utils.security import csrf_tokens_match

api_bp = Blueprint("api", __name__)

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@api_bp.before_request
def before_api_request():
    load_current_user()
    if request.method in UNSAFE_METHODS:
        expected = session.get("csrf_token")
        provided = request.headers.get("X-CSRF-Token")
        if not csrf_tokens_match(expected, provided or ""):
            raise ApiError(
                "CSRF_ERROR",
                "Jeton CSRF manquant ou invalide. Rechargez la page avant de réessayer.",
                403,
            )


from . import auth, dashboard, projects, tasks, tracking, users  # noqa: E402,F401

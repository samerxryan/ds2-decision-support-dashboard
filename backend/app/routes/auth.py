"""Authentification par session et jeton CSRF."""
from flask import request, session

from ..extensions import db
from ..models import User
from ..services.permissions import current_user, require_user
from ..utils.errors import ApiError, unauthorized
from ..utils.responses import ok
from ..utils.security import generate_csrf_token, verify_password
from ..utils.validators import ValidationBag, get_payload, parse_string
from .api import api_bp


@api_bp.get("/auth/csrf")
def issue_csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = generate_csrf_token()
        session["csrf_token"] = token
    return ok({"csrf_token": token})


@api_bp.post("/auth/login")
def login():
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    email = parse_string(data.get("email"), "email", bag, required=True, max_length=255)
    password = parse_string(data.get("password"), "password", bag, required=True, max_length=200)
    bag.raise_if_any()

    user = User.query.filter(db.func.lower(User.email) == email.lower()).first()
    if user is None or not verify_password(user.password_hash, password):
        raise ApiError("INVALID_CREDENTIALS", "Adresse e-mail ou mot de passe incorrect.", 401)
    if not user.is_active:
        raise ApiError("ACCOUNT_DISABLED", "Ce compte est désactivé.", 403)

    session.clear()
    session.permanent = True
    session["user_id"] = str(user.id)
    session["csrf_token"] = generate_csrf_token()
    return ok({"user": user.to_dict(), "csrf_token": session["csrf_token"]})


@api_bp.post("/auth/logout")
def logout():
    session.clear()
    return ok({"message": "Déconnexion effectuée."})


@api_bp.get("/auth/me")
def me():
    user = current_user()
    if user is None:
        raise unauthorized()
    token = session.get("csrf_token") or generate_csrf_token()
    session["csrf_token"] = token
    return ok({"user": user.to_dict(), "csrf_token": token})

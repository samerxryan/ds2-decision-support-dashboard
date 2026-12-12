"""Gestion des comptes utilisateurs (administrateur)."""
from flask import request

from ..extensions import db
from ..models import Role, User
from ..services.permissions import current_user, is_admin, require_user
from ..utils.errors import ApiError, conflict, forbidden, not_found
from ..utils.enums import ROLES
from ..utils.responses import created, ok, paginated, pagination_args
from ..utils.security import hash_password
from ..utils.validators import (
    ValidationBag,
    get_payload,
    parse_bool,
    parse_string,
)
from .api import api_bp


def _role_objects(names):
    roles = Role.query.filter(Role.name.in_(names)).all()
    found = {role.name for role in roles}
    missing = set(names) - found
    if missing:
        raise ApiError("VALIDATION_ERROR", "Rôle inconnu.", 422, {"roles": sorted(missing)})
    return roles


@api_bp.get("/users")
def list_users():
    user = require_user()
    if not (is_admin(user) or user.has_role("project_manager")):
        raise forbidden("Accès réservé aux administrateurs et chefs de projet.")
    page, per_page = pagination_args()
    query = User.query
    if request.args.get("active") == "true":
        query = query.filter(User.is_active.is_(True))
    if request.args.get("q"):
        term = f"%{request.args['q'].strip()}%"
        query = query.filter(db.or_(User.full_name.ilike(term), User.email.ilike(term)))
    total = query.count()
    users = query.order_by(User.full_name).offset((page - 1) * per_page).limit(per_page).all()
    return paginated([item.to_dict() for item in users], page, per_page, total)


@api_bp.post("/users")
def create_user():
    admin = require_user()
    if not is_admin(admin):
        raise forbidden("Seul un administrateur peut créer un compte.")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    full_name = parse_string(data.get("full_name"), "full_name", bag, required=True, max_length=150)
    email = parse_string(data.get("email"), "email", bag, required=True, max_length=255)
    password = _password(data, bag)
    job_title = parse_string(data.get("job_title"), "job_title", bag, max_length=120)
    roles = data.get("roles") or []
    if not isinstance(roles, list) or not roles:
        bag.add("roles", "Au moins un rôle est requis.")
    else:
        for role_name in roles:
            if role_name not in ROLES:
                bag.add("roles", "Rôle inconnu.")
                break
    bag.raise_if_any()
    if email and "@" not in email:
        raise ApiError("VALIDATION_ERROR", "Adresse e-mail invalide.", 422, {"email": "Adresse e-mail invalide."})
    if User.query.filter(db.func.lower(User.email) == email.lower()).first():
        raise conflict("Un compte utilise déjà cette adresse e-mail.")
    user = User(
        full_name=full_name,
        email=email.lower(),
        password_hash=hash_password(password),
        job_title=job_title,
        is_active=True,
    )
    user.roles = _role_objects(roles)
    db.session.add(user)
    db.session.commit()
    return created(user.to_dict())


def _password(data, bag):
    password = parse_string(data.get("password"), "password", bag, required=True, max_length=200)
    if password and len(password) < 8:
        bag.add("password", "Le mot de passe doit contenir au moins 8 caractères.")
    return password


@api_bp.get("/users/<uuid:user_id>")
def get_user(user_id):
    actor = require_user()
    if not is_admin(actor) and actor.id != user_id:
        raise forbidden("Accès non autorisé à ce compte.")
    user = db.session.get(User, user_id)
    if user is None:
        raise not_found("Utilisateur")
    return ok(user.to_dict())


@api_bp.patch("/users/<uuid:user_id>")
def update_user(user_id):
    admin = require_user()
    if not is_admin(admin):
        raise forbidden("Seul un administrateur peut modifier un compte.")
    user = db.session.get(User, user_id)
    if user is None:
        raise not_found("Utilisateur")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    if "full_name" in data:
        user.full_name = parse_string(data["full_name"], "full_name", bag, required=True, max_length=150)
    if "job_title" in data:
        user.job_title = parse_string(data["job_title"], "job_title", bag, max_length=120)
    if "email" in data:
        email = parse_string(data["email"], "email", bag, required=True, max_length=255)
        if email and "@" not in email:
            bag.add("email", "Adresse e-mail invalide.")
        if email:
            existing = User.query.filter(db.func.lower(User.email) == email.lower()).first()
            if existing and existing.id != user.id:
                bag.add("email", "Cette adresse est déjà utilisée.")
            user.email = email.lower()
    if "roles" in data:
        roles = data["roles"]
        if not isinstance(roles, list) or not roles:
            bag.add("roles", "Au moins un rôle est requis.")
        else:
            for role_name in roles:
                if role_name not in ROLES:
                    bag.add("roles", "Rôle inconnu.")
                    break
            else:
                user.roles = _role_objects(roles)
    bag.raise_if_any()
    db.session.commit()
    return ok(user.to_dict())


@api_bp.patch("/users/<uuid:user_id>/status")
def update_user_status(user_id):
    admin = require_user()
    if not is_admin(admin):
        raise forbidden("Seul un administrateur peut activer ou désactiver un compte.")
    user = db.session.get(User, user_id)
    if user is None:
        raise not_found("Utilisateur")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    is_active = parse_bool(data.get("is_active"), "is_active", bag)
    bag.raise_if_any()
    if user.id == admin.id and is_active is False:
        raise ApiError("FORBIDDEN", "Vous ne pouvez pas désactiver votre propre compte.", 403)
    user.is_active = is_active
    db.session.commit()
    return ok(user.to_dict())


@api_bp.get("/roles")
def list_roles():
    require_user()
    return ok({"data": [role.to_dict() for role in Role.query.order_by(Role.name).all()]})

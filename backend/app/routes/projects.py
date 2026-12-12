"""Projets et membres de projet."""
from datetime import datetime, timezone

from flask import request

from ..extensions import db
from ..models import AuditLog, Project, ProjectMember, User
from ..services.audit_service import log_action
from ..services.permissions import (
    accessible_projects_query,
    can_manage_project,
    current_user,
    get_project_or_403,
    is_admin,
    require_user,
)
from ..utils.enums import (
    METHODOLOGIES,
    PROJECT_ROLES,
    PROJECT_STATUSES,
)
from ..utils.errors import ApiError, conflict, forbidden, not_found
from ..utils.responses import created, no_content, ok, paginated, pagination_args
from ..utils.validators import (
    ValidationBag,
    get_payload,
    parse_choice,
    parse_date,
    parse_decimal,
    parse_string,
    parse_uuid,
)
from .api import api_bp


def _validate_project_dates(bag, start, end):
    if start and end and end < start:
        bag.add("end_date", "La date de fin doit être postérieure à la date de début.")


@api_bp.get("/projects")
def list_projects():
    user = require_user()
    page, per_page = pagination_args()
    query = accessible_projects_query(user)

    include_archived = request.args.get("include_archived") == "true"
    if not include_archived:
        query = query.filter(Project.archived_at.is_(None))
    status = request.args.get("status")
    if status:
        query = query.filter(Project.status == status)
    if request.args.get("q"):
        term = f"%{request.args['q'].strip()}%"
        query = query.filter(db.or_(Project.name.ilike(term), Project.description.ilike(term)))
    if request.args.get("owner_id"):
        bag = ValidationBag()
        owner_id = parse_uuid(request.args["owner_id"], "owner_id", bag)
        bag.raise_if_any()
        query = query.filter(Project.owner_id == owner_id)

    total = query.count()
    projects = (
        query.order_by(Project.updated_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
    )
    return paginated([project.to_dict(with_counts=True) for project in projects], page, per_page, total)


@api_bp.post("/projects")
def create_project():
    user = require_user()
    if not (is_admin(user) or user.has_role("project_manager")):
        raise forbidden("Seul un chef de projet ou un administrateur peut créer un projet.")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    name = parse_string(data.get("name"), "name", bag, required=True, max_length=180)
    description = parse_string(data.get("description"), "description", bag, max_length=5000)
    objective = parse_string(data.get("objective"), "objective", bag, max_length=5000)
    success_criteria = parse_string(data.get("success_criteria"), "success_criteria", bag, max_length=5000)
    methodology = parse_choice(data.get("methodology"), "methodology", bag, METHODOLOGIES, required=False)
    status = parse_choice(data.get("status") or "planned", "status", bag, PROJECT_STATUSES)
    start_date = parse_date(data.get("start_date"), "start_date", bag)
    end_date = parse_date(data.get("end_date"), "end_date", bag)
    budget = parse_decimal(data.get("budget"), "budget", bag, minimum=0)
    currency = parse_string(data.get("currency") or "TND", "currency", bag, max_length=3)
    _validate_project_dates(bag, start_date, end_date)
    bag.raise_if_any()

    project = Project(
        name=name,
        description=description,
        objective=objective,
        success_criteria=success_criteria,
        methodology=methodology,
        status=status,
        start_date=start_date,
        end_date=end_date,
        budget=budget,
        currency=(currency or "TND").upper(),
        owner_id=user.id,
    )
    db.session.add(project)
    db.session.flush()
    db.session.add(
        ProjectMember(project_id=project.id, user_id=user.id, project_role="manager")
    )
    log_action("project.created", "project", project.id, project.id, {"name": project.name})
    db.session.commit()
    return created(project.to_dict(with_counts=True))


@api_bp.get("/projects/<uuid:project_id>")
def get_project(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user)
    data = project.to_dict(with_counts=True)
    data["phases"] = [
        phase.to_dict(with_tasks=True)
        for phase in sorted(project.phases, key=lambda item: item.sequence_order)
    ]
    data["members"] = [member.to_dict() for member in project.members]
    data["permissions"] = {
        "can_manage": can_manage_project(user, project),
        "can_contribute": can_manage_project(user, project)
        or any(m.user_id == user.id and m.project_role == "contributor" for m in project.members),
        "role": (
            "admin"
            if is_admin(user)
            else ("manager" if project.owner_id == user.id else next(
                (m.project_role for m in project.members if m.user_id == user.id), None
            ))
        ),
    }
    return ok(data)


@api_bp.patch("/projects/<uuid:project_id>")
def update_project(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user, manage=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    if "name" in data:
        project.name = parse_string(data["name"], "name", bag, required=True, max_length=180)
    if "description" in data:
        project.description = parse_string(data["description"], "description", bag, max_length=5000, allow_blank=True)
    if "objective" in data:
        project.objective = parse_string(data["objective"], "objective", bag, max_length=5000, allow_blank=True)
    if "success_criteria" in data:
        project.success_criteria = parse_string(data["success_criteria"], "success_criteria", bag, max_length=5000, allow_blank=True)
    if "methodology" in data:
        project.methodology = parse_choice(data["methodology"], "methodology", bag, METHODOLOGIES, required=False)
    if "status" in data:
        project.status = parse_choice(data["status"], "status", bag, PROJECT_STATUSES)
    if "start_date" in data:
        project.start_date = parse_date(data["start_date"], "start_date", bag)
    if "end_date" in data:
        project.end_date = parse_date(data["end_date"], "end_date", bag)
    if "budget" in data:
        project.budget = parse_decimal(data["budget"], "budget", bag, minimum=0)
    if "currency" in data:
        project.currency = (parse_string(data["currency"], "currency", bag, max_length=3) or project.currency).upper()
    if "archived" in data:
        if data["archived"]:
            project.archived_at = datetime.now(timezone.utc)
            project.status = "archived"
        else:
            project.archived_at = None
            if project.status == "archived":
                project.status = "planned"
    _validate_project_dates(bag, project.start_date, project.end_date)
    bag.raise_if_any()
    log_action("project.updated", "project", project.id, project.id, {"name": project.name})
    db.session.commit()
    return ok(project.to_dict(with_counts=True))


@api_bp.delete("/projects/<uuid:project_id>")
def archive_project(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user, manage=True)
    project.archived_at = datetime.now(timezone.utc)
    project.status = "archived"
    log_action("project.archived", "project", project.id, project.id, {"name": project.name})
    db.session.commit()
    return ok({"message": "Le projet a été archivé.", "project": project.to_dict(with_counts=True)})


@api_bp.get("/projects/<uuid:project_id>/members")
def list_members(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user)
    return ok({"data": [member.to_dict() for member in project.members]})


@api_bp.post("/projects/<uuid:project_id>/members")
def add_member(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user, manage=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    user_id = parse_uuid(data.get("user_id"), "user_id", bag)
    project_role = parse_choice(data.get("project_role") or "contributor", "project_role", bag, PROJECT_ROLES)
    bag.raise_if_any()
    member_user = db.session.get(User, user_id)
    if member_user is None:
        raise not_found("Utilisateur")
    if not member_user.is_active:
        raise ApiError("INACTIVE_USER", "Impossible d'affecter un utilisateur inactif.", 422)
    if member_user.id == project.owner_id:
        raise conflict("Le responsable du projet est déjà membre.")
    existing = ProjectMember.query.filter_by(project_id=project.id, user_id=user_id).first()
    if existing:
        raise conflict("Cet utilisateur est déjà membre du projet.")
    member = ProjectMember(project_id=project.id, user_id=user_id, project_role=project_role)
    db.session.add(member)
    log_action(
        "project.member_added",
        "project_member",
        member.id,
        project.id,
        {"user": member_user.full_name, "role": project_role},
    )
    db.session.commit()
    return created(member.to_dict())


@api_bp.patch("/projects/<uuid:project_id>/members/<uuid:member_id>")
def update_member(project_id, member_id):
    user = require_user()
    project = get_project_or_403(project_id, user, manage=True)
    member = db.session.get(ProjectMember, member_id)
    if member is None or member.project_id != project.id:
        raise not_found("Membre")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    project_role = parse_choice(data.get("project_role"), "project_role", bag, PROJECT_ROLES)
    bag.raise_if_any()
    if member.user_id == project.owner_id:
        raise conflict("Le rôle du responsable du projet ne peut pas être modifié.")
    member.project_role = project_role
    db.session.commit()
    return ok(member.to_dict())


@api_bp.delete("/projects/<uuid:project_id>/members/<uuid:member_id>")
def remove_member(project_id, member_id):
    user = require_user()
    project = get_project_or_403(project_id, user, manage=True)
    member = db.session.get(ProjectMember, member_id)
    if member is None or member.project_id != project.id:
        raise not_found("Membre")
    if member.user_id == project.owner_id:
        raise conflict("Le responsable du projet ne peut pas être retiré.")
    db.session.delete(member)
    log_action("project.member_removed", "project_member", member.id, project.id, {})
    db.session.commit()
    return no_content()


@api_bp.get("/projects/<uuid:project_id>/activity")
def project_activity(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user)
    logs = (
        AuditLog.query.filter(AuditLog.project_id == project.id)
        .order_by(AuditLog.created_at.desc())
        .limit(25)
        .all()
    )
    return ok({"data": [entry.to_dict() for entry in logs]})

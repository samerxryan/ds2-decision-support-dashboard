"""Contrôle d'accès et règles de permissions côté serveur."""
from datetime import timedelta

from flask import g, session

from ..extensions import db
from ..models import Project, ProjectMember, TaskAssignment, User
from ..utils.errors import forbidden, unauthorized


def load_current_user():
    user_id = session.get("user_id")
    if not user_id:
        g.user = None
        return None
    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        session.clear()
        g.user = None
        return None
    g.user = user
    return user


def current_user():
    return getattr(g, "user", None)


def require_user():
    user = current_user()
    if user is None:
        raise unauthorized()
    return user


def is_admin(user):
    return user is not None and user.has_role("admin")


def user_role_names(user):
    return user.role_names() if user else []


def is_project_member(user, project_id):
    if user is None or project_id is None:
        return False
    return (
        db.session.query(ProjectMember.id)
        .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == user.id)
        .first()
        is not None
    )


def project_role(user, project):
    if user is None or project is None:
        return None
    if project.owner_id == user.id:
        return "manager"
    for member in project.members:
        if member.user_id == user.id:
            return member.project_role
    return None


def can_view_project(user, project):
    if user is None or project is None:
        return False
    if is_admin(user):
        return True
    return project_role(user, project) is not None


def can_manage_project(user, project):
    if user is None or project is None:
        return False
    if is_admin(user):
        return True
    return project_role(user, project) == "manager"


def can_contribute(user, project):
    return can_manage_project(user, project) or project_role(user, project) == "contributor"


def can_update_task(user, task):
    if user is None or task is None:
        return False
    project = task.phase.project if task.phase else None
    if can_manage_project(user, project):
        return True
    if project_role(user, project) != "contributor":
        return False
    return (
        db.session.query(TaskAssignment.id)
        .filter(TaskAssignment.task_id == task.id, TaskAssignment.user_id == user.id)
        .first()
        is not None
    )


def accessible_projects_query(user):
    query = Project.query
    if is_admin(user):
        return query
    member_ids = db.session.query(ProjectMember.project_id).filter(
        ProjectMember.user_id == user.id
    )
    return query.filter((Project.owner_id == user.id) | (Project.id.in_(member_ids)))


def get_project_or_403(project_id, user, manage=False):
    from ..utils.errors import not_found

    project = db.session.get(Project, project_id)
    if project is None:
        raise not_found("Projet")
    if manage and not can_manage_project(user, project):
        raise forbidden("Vous n'avez pas les droits de gestion sur ce projet.")
    if not manage and not can_view_project(user, project):
        raise forbidden("Vous n'avez pas accès à ce projet.")
    return project


def ensure_member(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        from ..utils.errors import not_found

        raise not_found("Utilisateur")
    return user

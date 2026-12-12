"""Phases, tâches, dépendances et affectations."""
from datetime import date

from flask import request

from ..extensions import db
from ..models import Phase, ProjectMember, Task, TaskAssignment, TaskDependency, User
from ..services.audit_service import log_action
from ..services.permissions import (
    can_manage_project,
    can_update_task,
    can_view_project,
    require_user,
)
from ..services.schedule_service import project_dependencies, would_create_cycle
from ..utils.enums import DEPENDENCY_TYPES, PRIORITIES, PROJECT_STATUSES, TASK_STATUSES
from ..utils.errors import ApiError, conflict, forbidden, not_found
from ..utils.responses import created, no_content, ok
from ..utils.validators import (
    ValidationBag,
    get_payload,
    parse_choice,
    parse_date,
    parse_decimal,
    parse_int,
    parse_string,
    parse_uuid,
)
from .api import api_bp


def _get_phase(phase_id, user, manage=False):
    phase = db.session.get(Phase, phase_id)
    if phase is None:
        raise not_found("Phase")
    project = phase.project
    if manage and not can_manage_project(user, project):
        raise forbidden("Vous n'avez pas les droits de gestion sur ce projet.")
    if not manage and not can_view_project(user, project):
        raise forbidden("Vous n'avez pas accès à ce projet.")
    return phase


def _get_task(task_id, user, manage=False):
    task = db.session.get(Task, task_id)
    if task is None:
        raise not_found("Tâche")
    project = task.phase.project
    if manage and not can_manage_project(user, project):
        raise forbidden("Vous n'avez pas les droits de gestion sur ce projet.")
    if not manage and not can_view_project(user, project):
        raise forbidden("Vous n'avez pas accès à ce projet.")
    return task


def _validate_dates(bag, start, end, prefix=""):
    if start and end and end < start:
        key = f"{prefix}end_date" if prefix else "end_date"
        bag.add(key, "La date de fin doit être postérieure ou égale à la date de début.")


# ---------------------------------------------------------------- phases
@api_bp.get("/projects/<uuid:project_id>/phases")
def list_phases(project_id):
    from ..models import Project

    user = require_user()
    project = db.session.get(Project, project_id)
    if project is None:
        raise not_found("Projet")
    if not can_view_project(user, project):
        raise forbidden("Vous n'avez pas accès à ce projet.")
    phases = sorted(project.phases, key=lambda item: item.sequence_order)
    return ok({"data": [phase.to_dict(with_tasks=True) for phase in phases]})


@api_bp.post("/projects/<uuid:project_id>/phases")
def create_phase(project_id):
    from ..models import Project

    user = require_user()
    project = db.session.get(Project, project_id)
    if project is None:
        raise not_found("Projet")
    if not can_manage_project(user, project):
        raise forbidden("Vous n'avez pas les droits de gestion sur ce projet.")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    name = parse_string(data.get("name"), "name", bag, required=True, max_length=160)
    description = parse_string(data.get("description"), "description", bag, max_length=5000)
    start_date = parse_date(data.get("start_date"), "start_date", bag)
    end_date = parse_date(data.get("end_date"), "end_date", bag)
    status = parse_choice(data.get("status") or "planned", "status", bag, PROJECT_STATUSES, required=False)
    sequence_order = parse_int(data.get("sequence_order"), "sequence_order", bag, minimum=1)
    _validate_dates(bag, start_date, end_date)
    bag.raise_if_any()

    if sequence_order is None:
        sequence_order = max((phase.sequence_order for phase in project.phases), default=0) + 1
    existing = Phase.query.filter_by(project_id=project.id, sequence_order=sequence_order).first()
    if existing:
        raise conflict("Cet ordre de phase est déjà utilisé.")
    phase = Phase(
        project_id=project.id,
        name=name,
        description=description,
        start_date=start_date,
        end_date=end_date,
        status=status or "planned",
        sequence_order=sequence_order,
    )
    db.session.add(phase)
    db.session.flush()
    log_action("phase.created", "phase", phase.id, project.id, {"name": phase.name})
    db.session.commit()
    return created(phase.to_dict(with_tasks=True))


@api_bp.patch("/phases/<uuid:phase_id>")
def update_phase(phase_id):
    user = require_user()
    phase = _get_phase(phase_id, user, manage=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    if "name" in data:
        phase.name = parse_string(data["name"], "name", bag, required=True, max_length=160)
    if "description" in data:
        phase.description = parse_string(data["description"], "description", bag, max_length=5000, allow_blank=True)
    if "start_date" in data:
        phase.start_date = parse_date(data["start_date"], "start_date", bag)
    if "end_date" in data:
        phase.end_date = parse_date(data["end_date"], "end_date", bag)
    if "status" in data:
        phase.status = parse_choice(data["status"], "status", bag, PROJECT_STATUSES)
    if "sequence_order" in data:
        new_order = parse_int(data["sequence_order"], "sequence_order", bag, minimum=1)
        if new_order and new_order != phase.sequence_order:
            existing = Phase.query.filter_by(project_id=phase.project_id, sequence_order=new_order).first()
            if existing and existing.id != phase.id:
                bag.add("sequence_order", "Cet ordre de phase est déjà utilisé.")
            phase.sequence_order = new_order
    _validate_dates(bag, phase.start_date, phase.end_date)
    bag.raise_if_any()
    log_action("phase.updated", "phase", phase.id, phase.project_id, {"name": phase.name})
    db.session.commit()
    return ok(phase.to_dict(with_tasks=True))


@api_bp.delete("/phases/<uuid:phase_id>")
def delete_phase(phase_id):
    user = require_user()
    phase = _get_phase(phase_id, user, manage=True)
    project_id = phase.project_id
    name = phase.name
    db.session.delete(phase)
    log_action("phase.deleted", "phase", phase_id, project_id, {"name": name})
    db.session.commit()
    return no_content()


# ---------------------------------------------------------------- tâches
@api_bp.get("/projects/<uuid:project_id>/tasks")
def list_project_tasks(project_id):
    from ..models import Project

    user = require_user()
    project = db.session.get(Project, project_id)
    if project is None:
        raise not_found("Projet")
    if not can_view_project(user, project):
        raise forbidden("Vous n'avez pas accès à ce projet.")
    tasks = []
    for phase in sorted(project.phases, key=lambda item: item.sequence_order):
        tasks.extend(phase.tasks)
    return ok({"data": [task.to_dict() for task in tasks]})


@api_bp.get("/phases/<uuid:phase_id>/tasks")
def list_phase_tasks(phase_id):
    user = require_user()
    phase = _get_phase(phase_id, user)
    return ok({"data": [task.to_dict() for task in phase.tasks]})


@api_bp.post("/phases/<uuid:phase_id>/tasks")
def create_task(phase_id):
    user = require_user()
    phase = _get_phase(phase_id, user, manage=True)
    data = get_payload(request.get_json(silent=True))

    bag = ValidationBag()
    title = parse_string(data.get("title"), "title", bag, required=True, max_length=180)
    description = parse_string(data.get("description"), "description", bag, max_length=5000)
    entry_criteria = parse_string(data.get("entry_criteria"), "entry_criteria", bag, max_length=5000)
    activities = parse_string(data.get("activities"), "activities", bag, max_length=5000)
    outputs = parse_string(data.get("outputs"), "outputs", bag, max_length=5000)
    responsibility_notes = parse_string(data.get("responsibility_notes"), "responsibility_notes", bag, max_length=5000)
    status = parse_choice(data.get("status") or "todo", "status", bag, TASK_STATUSES)
    priority = parse_choice(data.get("priority") or "medium", "priority", bag, PRIORITIES)
    progress = parse_decimal(data.get("progress") if data.get("progress") is not None else 0, "progress", bag, minimum=0, maximum=100)
    planned_start = parse_date(data.get("planned_start"), "planned_start", bag)
    planned_end = parse_date(data.get("planned_end"), "planned_end", bag)
    actual_start = parse_date(data.get("actual_start"), "actual_start", bag)
    actual_end = parse_date(data.get("actual_end"), "actual_end", bag)
    duration = parse_int(data.get("estimated_duration_days"), "estimated_duration_days", bag, minimum=0, maximum=3650)
    planned_cost = parse_decimal(data.get("planned_cost"), "planned_cost", bag, minimum=0)
    actual_cost = parse_decimal(data.get("actual_cost"), "actual_cost", bag, minimum=0)
    _validate_dates(bag, planned_start, planned_end)
    _validate_dates(bag, actual_start, actual_end)
    bag.raise_if_any()

    if duration is None and planned_start and planned_end:
        duration = (planned_end - planned_start).days
    if status == "done":
        progress = 100
    if progress is not None and float(progress) >= 100 and status != "done":
        status = "done"

    task = Task(
        phase_id=phase.id,
        title=title,
        description=description,
        entry_criteria=entry_criteria,
        activities=activities,
        outputs=outputs,
        responsibility_notes=responsibility_notes,
        status=status,
        priority=priority,
        progress=progress if progress is not None else 0,
        planned_start=planned_start,
        planned_end=planned_end,
        actual_start=actual_start,
        actual_end=actual_end,
        estimated_duration_days=duration,
        planned_cost=planned_cost,
        actual_cost=actual_cost,
    )
    _apply_status_rules(task)
    db.session.add(task)
    db.session.flush()
    log_action("task.created", "task", task.id, phase.project_id, {"title": task.title})
    db.session.commit()
    return created(task.to_dict())


@api_bp.get("/tasks/<uuid:task_id>")
def get_task(task_id):
    user = require_user()
    task = _get_task(task_id, user)
    data = task.to_dict()
    data["dependencies"] = [
        dependency.to_dict()
        for dependency in TaskDependency.query.filter(
            db.or_(
                TaskDependency.predecessor_task_id == task.id,
                TaskDependency.successor_task_id == task.id,
            )
        ).all()
    ]
    project = task.phase.project
    data["available_predecessors"] = [
        {"id": str(other.id), "title": other.title, "phase_name": other.phase.name}
        for other in _project_tasks(project)
        if other.id != task.id
    ]
    return ok(data)


def _project_tasks(project):
    tasks = []
    for phase in sorted(project.phases, key=lambda item: item.sequence_order):
        tasks.extend(phase.tasks)
    return tasks


@api_bp.patch("/tasks/<uuid:task_id>")
def update_task(task_id):
    user = require_user()
    task = _get_task(task_id, user)
    if not can_manage_project(user, task.phase.project):
        raise forbidden("Modification complète réservée au chef de projet.")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()

    if "title" in data:
        task.title = parse_string(data["title"], "title", bag, required=True, max_length=180)
    text_fields = (
        "description",
        "entry_criteria",
        "activities",
        "outputs",
        "responsibility_notes",
        "blocked_reason",
    )
    for field in text_fields:
        if field in data:
            setattr(task, field, parse_string(data[field], field, bag, max_length=5000, allow_blank=True))
    if "status" in data:
        task.status = parse_choice(data["status"], "status", bag, TASK_STATUSES)
    if "priority" in data:
        task.priority = parse_choice(data["priority"], "priority", bag, PRIORITIES)
    if "progress" in data:
        task.progress = parse_decimal(data["progress"], "progress", bag, minimum=0, maximum=100)
    if "planned_start" in data:
        task.planned_start = parse_date(data["planned_start"], "planned_start", bag)
    if "planned_end" in data:
        task.planned_end = parse_date(data["planned_end"], "planned_end", bag)
    if "actual_start" in data:
        task.actual_start = parse_date(data["actual_start"], "actual_start", bag)
    if "actual_end" in data:
        task.actual_end = parse_date(data["actual_end"], "actual_end", bag)
    if "estimated_duration_days" in data:
        task.estimated_duration_days = parse_int(
            data["estimated_duration_days"], "estimated_duration_days", bag, minimum=0, maximum=3650
        )
    if "planned_cost" in data:
        task.planned_cost = parse_decimal(data["planned_cost"], "planned_cost", bag, minimum=0)
    if "actual_cost" in data:
        task.actual_cost = parse_decimal(data["actual_cost"], "actual_cost", bag, minimum=0)

    _validate_dates(bag, task.planned_start, task.planned_end, "planned_")
    _validate_dates(bag, task.actual_start, task.actual_end, "actual_")
    bag.raise_if_any()
    _apply_status_rules(task)
    log_action("task.updated", "task", task.id, task.phase.project_id, {"title": task.title})
    db.session.commit()
    return ok(task.to_dict())


@api_bp.patch("/tasks/<uuid:task_id>/progress")
def update_task_progress(task_id):
    user = require_user()
    task = _get_task(task_id, user)
    if not can_update_task(user, task):
        raise forbidden("Vous ne pouvez mettre à jour que les tâches qui vous sont affectées.")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    progress = None
    status = None
    if "progress" in data:
        progress = parse_decimal(data["progress"], "progress", bag, minimum=0, maximum=100)
    if "status" in data:
        status = parse_choice(data["status"], "status", bag, TASK_STATUSES)
    blocked_reason = None
    if "blocked_reason" in data:
        blocked_reason = parse_string(data["blocked_reason"], "blocked_reason", bag, max_length=5000, allow_blank=True)
    if progress is None and status is None:
        bag.add("progress", "Renseignez un avancement ou un statut.")
    bag.raise_if_any()

    if progress is not None:
        task.progress = progress
    if status is not None:
        task.status = status
    if blocked_reason is not None:
        task.blocked_reason = blocked_reason
    if task.status == "blocked" and not task.blocked_reason:
        task.blocked_reason = "Blocage signalé sans précision."
    if task.status != "blocked":
        task.blocked_reason = None
    _apply_status_rules(task)
    log_action(
        "task.progress_updated",
        "task",
        task.id,
        task.phase.project_id,
        {"progress": float(task.progress), "status": task.status},
    )
    db.session.commit()
    return ok(task.to_dict())


def _apply_status_rules(task):
    if task.status == "done":
        task.progress = 100
        if task.actual_end is None:
            task.actual_end = date.today()
        if task.actual_start is None:
            task.actual_start = task.planned_start or date.today()
    elif task.status == "in_progress":
        if task.actual_start is None:
            task.actual_start = date.today()
    if task.progress is not None and float(task.progress) >= 100 and task.status != "done":
        task.status = "done"
        if task.actual_end is None:
            task.actual_end = date.today()


@api_bp.delete("/tasks/<uuid:task_id>")
def delete_task(task_id):
    user = require_user()
    task = _get_task(task_id, user, manage=True)
    linked = TaskDependency.query.filter(
        db.or_(
            TaskDependency.predecessor_task_id == task.id,
            TaskDependency.successor_task_id == task.id,
        )
    ).count()
    if linked:
        raise conflict(
            "Cette tâche est référencée par des dépendances. Supprimez d'abord les dépendances."
        )
    project_id = task.phase.project_id
    title = task.title
    db.session.delete(task)
    log_action("task.deleted", "task", task_id, project_id, {"title": title})
    db.session.commit()
    return no_content()


# ---------------------------------------------------------------- dépendances
@api_bp.get("/tasks/<uuid:task_id>/dependencies")
def list_dependencies(task_id):
    user = require_user()
    task = _get_task(task_id, user)
    dependencies = TaskDependency.query.filter(
        db.or_(
            TaskDependency.predecessor_task_id == task.id,
            TaskDependency.successor_task_id == task.id,
        )
    ).all()
    return ok({"data": [dependency.to_dict() for dependency in dependencies]})


@api_bp.post("/tasks/<uuid:task_id>/dependencies")
def add_dependency(task_id):
    user = require_user()
    task = _get_task(task_id, user)
    project = task.phase.project
    if not can_manage_project(user, project):
        raise forbidden("Seul le chef de projet peut modifier les dépendances.")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    predecessor_id = parse_uuid(data.get("predecessor_task_id"), "predecessor_task_id", bag)
    dependency_type = parse_choice(data.get("dependency_type") or "FS", "dependency_type", bag, DEPENDENCY_TYPES)
    lag_days = parse_int(data.get("lag_days") if data.get("lag_days") is not None else 0, "lag_days", bag, minimum=-365, maximum=365)
    bag.raise_if_any()
    if predecessor_id == task.id:
        raise ApiError("VALIDATION_ERROR", "Une tâche ne peut pas dépendre d'elle-même.", 422, {"predecessor_task_id": "Tâche identique."})
    predecessor = db.session.get(Task, predecessor_id)
    if predecessor is None:
        raise not_found("Tâche prédécesseur")
    if predecessor.phase.project_id != project.id:
        raise ApiError("VALIDATION_ERROR", "La dépendance doit relier deux tâches du même projet.", 422)
    existing = TaskDependency.query.filter_by(
        predecessor_task_id=predecessor.id, successor_task_id=task.id
    ).first()
    if existing:
        raise conflict("Cette dépendance existe déjà.")
    all_ids = [item.id for item in _project_tasks(project)]
    edges = project_dependencies(project, all_ids)
    if would_create_cycle(predecessor.id, task.id, edges, all_ids):
        raise conflict("Cette dépendance créerait un cycle dans le réseau des tâches.")
    dependency = TaskDependency(
        predecessor_task_id=predecessor.id,
        successor_task_id=task.id,
        dependency_type=dependency_type or "FS",
        lag_days=lag_days or 0,
    )
    db.session.add(dependency)
    log_action(
        "dependency.created",
        "task_dependency",
        dependency.id,
        project.id,
        {"predecessor": str(predecessor.id), "successor": str(task.id)},
    )
    db.session.commit()
    return created(dependency.to_dict())


@api_bp.delete("/tasks/<uuid:task_id>/dependencies/<uuid:dependency_id>")
def delete_dependency(task_id, dependency_id):
    user = require_user()
    task = _get_task(task_id, user)
    project = task.phase.project
    if not can_manage_project(user, project):
        raise forbidden("Seul le chef de projet peut modifier les dépendances.")
    dependency = db.session.get(TaskDependency, dependency_id)
    if dependency is None or task.id not in (dependency.predecessor_task_id, dependency.successor_task_id):
        raise not_found("Dépendance")
    db.session.delete(dependency)
    log_action("dependency.deleted", "task_dependency", dependency_id, project.id, {})
    db.session.commit()
    return no_content()


# ---------------------------------------------------------------- affectations
@api_bp.get("/tasks/<uuid:task_id>/assignments")
def list_assignments(task_id):
    user = require_user()
    task = _get_task(task_id, user)
    return ok({"data": [assignment.to_dict() for assignment in task.assignments]})


@api_bp.post("/tasks/<uuid:task_id>/assignments")
def add_assignment(task_id):
    user = require_user()
    task = _get_task(task_id, user)
    project = task.phase.project
    if not can_manage_project(user, project):
        raise forbidden("Seul le chef de projet peut affecter des membres.")
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    user_id = parse_uuid(data.get("user_id"), "user_id", bag)
    allocation = parse_decimal(
        data.get("allocation_percent") if data.get("allocation_percent") is not None else 100,
        "allocation_percent",
        bag,
        minimum=0,
        maximum=100,
    )
    bag.raise_if_any()
    member_user = db.session.get(User, user_id)
    if member_user is None:
        raise not_found("Utilisateur")
    if not member_user.is_active:
        raise ApiError("INACTIVE_USER", "Impossible d'affecter un utilisateur inactif.", 422)
    is_member = (
        db.session.query(ProjectMember.id)
        .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == user_id)
        .first()
        is not None
    )
    if not is_member:
        raise ApiError("NOT_PROJECT_MEMBER", "Cet utilisateur n'est pas membre du projet.", 422)
    existing = TaskAssignment.query.filter_by(task_id=task.id, user_id=user_id).first()
    if existing:
        raise conflict("Ce membre est déjà affecté à la tâche.")
    assignment = TaskAssignment(
        task_id=task.id, user_id=user_id, allocation_percent=allocation if allocation is not None else 100
    )
    db.session.add(assignment)
    log_action(
        "assignment.created",
        "task_assignment",
        assignment.id,
        project.id,
        {"task": task.title, "user": member_user.full_name},
    )
    db.session.commit()
    return created(assignment.to_dict())


@api_bp.delete("/tasks/<uuid:task_id>/assignments/<uuid:assignment_id>")
def delete_assignment(task_id, assignment_id):
    user = require_user()
    task = _get_task(task_id, user)
    project = task.phase.project
    if not can_manage_project(user, project):
        raise forbidden("Seul le chef de projet peut modifier les affectations.")
    assignment = db.session.get(TaskAssignment, assignment_id)
    if assignment is None or assignment.task_id != task.id:
        raise not_found("Affectation")
    db.session.delete(assignment)
    db.session.commit()
    return no_content()

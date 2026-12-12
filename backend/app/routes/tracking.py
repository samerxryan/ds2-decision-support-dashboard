"""Suivi : coûts, contrôles qualité, risques et décisions."""
from datetime import date, datetime, timezone

from flask import request

from ..extensions import db
from ..models import CostEntry, Decision, Project, QualityCheck, Risk, Task, User
from ..services.audit_service import log_action
from ..services.permissions import (
    can_contribute,
    can_manage_project,
    can_view_project,
    require_user,
)
from ..utils.enums import DECISION_STATUSES, QUALITY_RESULTS, RISK_STATUSES
from ..utils.errors import ApiError, forbidden, not_found
from ..utils.responses import created, ok
from ..utils.validators import (
    ValidationBag,
    get_payload,
    parse_choice,
    parse_date,
    parse_datetime,
    parse_decimal,
    parse_int,
    parse_string,
    parse_uuid,
)
from .api import api_bp


def _get_project(project_id, user, manage=False, contribute=False):
    project = db.session.get(Project, project_id)
    if project is None:
        raise not_found("Projet")
    if manage and not can_manage_project(user, project):
        raise forbidden("Vous n'avez pas les droits de gestion sur ce projet.")
    if contribute and not can_contribute(user, project):
        raise forbidden("Vous n'avez pas les droits de contribution sur ce projet.")
    if not (manage or contribute) and not can_view_project(user, project):
        raise forbidden("Vous n'avez pas accès à ce projet.")
    return project


def _related_task(project, task_id, bag):
    if task_id in (None, ""):
        return None
    parsed = parse_uuid(task_id, "task_id", bag)
    if parsed is None:
        return None
    task = db.session.get(Task, parsed)
    if task is None:
        bag.add("task_id", "Tâche introuvable.")
        return None
    if task.phase.project_id != project.id:
        bag.add("task_id", "La tâche doit appartenir au même projet.")
        return None
    return task


# ---------------------------------------------------------------- coûts
@api_bp.get("/projects/<uuid:project_id>/costs")
def list_costs(project_id):
    user = require_user()
    project = _get_project(project_id, user)
    entries = (
        CostEntry.query.filter(CostEntry.project_id == project.id)
        .order_by(CostEntry.entry_date.desc(), CostEntry.created_at.desc())
        .all()
    )
    return ok({"data": [entry.to_dict() for entry in entries]})


@api_bp.post("/projects/<uuid:project_id>/costs")
def create_cost(project_id):
    user = require_user()
    project = _get_project(project_id, user, manage=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    label = parse_string(data.get("label"), "label", bag, required=True, max_length=180)
    amount = parse_decimal(data.get("amount"), "amount", bag, required=True, minimum=0)
    entry_date = parse_date(data.get("entry_date"), "entry_date", bag, required=True)
    category = parse_string(data.get("category"), "category", bag, max_length=60)
    task = _related_task(project, data.get("task_id"), bag)
    bag.raise_if_any()
    entry = CostEntry(
        project_id=project.id,
        task_id=task.id if task else None,
        label=label,
        amount=amount,
        entry_date=entry_date,
        category=category,
        created_by=user.id,
    )
    db.session.add(entry)
    log_action("cost.created", "cost_entry", entry.id, project.id, {"label": label, "amount": float(amount)})
    db.session.commit()
    return created(entry.to_dict())


# ---------------------------------------------------------------- qualité
@api_bp.get("/projects/<uuid:project_id>/quality-checks")
def list_quality_checks(project_id):
    user = require_user()
    project = _get_project(project_id, user)
    checks = (
        QualityCheck.query.filter(QualityCheck.project_id == project.id)
        .order_by(QualityCheck.created_at.desc())
        .all()
    )
    return ok({"data": [check.to_dict() for check in checks]})


@api_bp.post("/projects/<uuid:project_id>/quality-checks")
def create_quality_check(project_id):
    user = require_user()
    project = _get_project(project_id, user, contribute=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    title = parse_string(data.get("title"), "title", bag, required=True, max_length=180)
    criteria = parse_string(data.get("criteria"), "criteria", bag, max_length=5000)
    result = parse_choice(data.get("result") or "pending", "result", bag, QUALITY_RESULTS)
    notes = parse_string(data.get("notes"), "notes", bag, max_length=5000)
    checked_at = parse_datetime(data.get("checked_at"), "checked_at", bag)
    task = _related_task(project, data.get("task_id"), bag)
    bag.raise_if_any()
    if checked_at is None and result != "pending":
        checked_at = datetime.now(timezone.utc)
    check = QualityCheck(
        project_id=project.id,
        task_id=task.id if task else None,
        title=title,
        criteria=criteria,
        result=result,
        checked_at=checked_at,
        checked_by=user.id,
        notes=notes,
    )
    db.session.add(check)
    log_action("quality.created", "quality_check", check.id, project.id, {"title": title, "result": result})
    db.session.commit()
    return created(check.to_dict())


@api_bp.patch("/quality-checks/<uuid:check_id>")
def update_quality_check(check_id):
    user = require_user()
    check = db.session.get(QualityCheck, check_id)
    if check is None:
        raise not_found("Contrôle qualité")
    project = _get_project(check.project_id, user, contribute=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    if "title" in data:
        check.title = parse_string(data["title"], "title", bag, required=True, max_length=180)
    if "criteria" in data:
        check.criteria = parse_string(data["criteria"], "criteria", bag, max_length=5000, allow_blank=True)
    if "result" in data:
        check.result = parse_choice(data["result"], "result", bag, QUALITY_RESULTS)
    if "notes" in data:
        check.notes = parse_string(data["notes"], "notes", bag, max_length=5000, allow_blank=True)
    if "checked_at" in data:
        check.checked_at = parse_datetime(data["checked_at"], "checked_at", bag)
    if "task_id" in data:
        task = _related_task(project, data["task_id"], bag)
        check.task_id = task.id if task else None
    bag.raise_if_any()
    if check.checked_at is None and check.result != "pending":
        check.checked_at = datetime.now(timezone.utc)
    check.checked_by = user.id
    log_action("quality.updated", "quality_check", check.id, project.id, {"result": check.result})
    db.session.commit()
    return ok(check.to_dict())


# ---------------------------------------------------------------- risques
@api_bp.get("/projects/<uuid:project_id>/risks")
def list_risks(project_id):
    user = require_user()
    project = _get_project(project_id, user)
    risks = Risk.query.filter(Risk.project_id == project.id).order_by(Risk.created_at.desc()).all()
    return ok({"data": [risk.to_dict() for risk in risks]})


@api_bp.post("/projects/<uuid:project_id>/risks")
def create_risk(project_id):
    user = require_user()
    project = _get_project(project_id, user, contribute=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    title = parse_string(data.get("title"), "title", bag, required=True, max_length=180)
    description = parse_string(data.get("description"), "description", bag, max_length=5000)
    probability = parse_int(data.get("probability"), "probability", bag, minimum=1, maximum=5)
    impact = parse_int(data.get("impact"), "impact", bag, minimum=1, maximum=5)
    mitigation_plan = parse_string(data.get("mitigation_plan"), "mitigation_plan", bag, max_length=5000)
    status = parse_choice(data.get("status") or "open", "status", bag, RISK_STATUSES)
    owner_id = None
    owner_name = None
    if data.get("owner_id"):
        owner_id = parse_uuid(data.get("owner_id"), "owner_id", bag)
        if owner_id:
            owner = db.session.get(User, owner_id)
            if owner is None:
                bag.add("owner_id", "Responsable introuvable.")
            else:
                owner_name = owner.full_name
    bag.raise_if_any()
    risk = Risk(
        project_id=project.id,
        title=title,
        description=description,
        probability=probability,
        impact=impact,
        mitigation_plan=mitigation_plan,
        status=status,
        owner_id=owner_id,
    )
    db.session.add(risk)
    log_action("risk.created", "risk", risk.id, project.id, {"title": title, "owner": owner_name})
    db.session.commit()
    return created(risk.to_dict())


@api_bp.patch("/risks/<uuid:risk_id>")
def update_risk(risk_id):
    user = require_user()
    risk = db.session.get(Risk, risk_id)
    if risk is None:
        raise not_found("Risque")
    _get_project(risk.project_id, user, manage=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    if "title" in data:
        risk.title = parse_string(data["title"], "title", bag, required=True, max_length=180)
    if "description" in data:
        risk.description = parse_string(data["description"], "description", bag, max_length=5000, allow_blank=True)
    if "probability" in data:
        risk.probability = parse_int(data["probability"], "probability", bag, minimum=1, maximum=5)
    if "impact" in data:
        risk.impact = parse_int(data["impact"], "impact", bag, minimum=1, maximum=5)
    if "mitigation_plan" in data:
        risk.mitigation_plan = parse_string(data["mitigation_plan"], "mitigation_plan", bag, max_length=5000, allow_blank=True)
    if "status" in data:
        risk.status = parse_choice(data["status"], "status", bag, RISK_STATUSES)
    if "owner_id" in data:
        if data["owner_id"] in (None, ""):
            risk.owner_id = None
        else:
            owner_id = parse_uuid(data["owner_id"], "owner_id", bag)
            if owner_id and db.session.get(User, owner_id) is None:
                bag.add("owner_id", "Responsable introuvable.")
            else:
                risk.owner_id = owner_id
    if risk.probability is not None and risk.impact is not None and risk.probability * risk.impact < 1:
        bag.add("probability", "Combinaison probabilité/impact invalide.")
    bag.raise_if_any()
    db.session.commit()
    return ok(risk.to_dict())


# ---------------------------------------------------------------- décisions
@api_bp.get("/projects/<uuid:project_id>/decisions")
def list_decisions(project_id):
    user = require_user()
    project = _get_project(project_id, user)
    decisions = (
        Decision.query.filter(Decision.project_id == project.id)
        .order_by(Decision.decided_at.desc())
        .all()
    )
    return ok({"data": [decision.to_dict() for decision in decisions]})


@api_bp.post("/projects/<uuid:project_id>/decisions")
def create_decision(project_id):
    user = require_user()
    project = _get_project(project_id, user, manage=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    title = parse_string(data.get("title"), "title", bag, required=True, max_length=180)
    context = parse_string(data.get("context"), "context", bag, max_length=5000)
    decision_text = parse_string(data.get("decision_text"), "decision_text", bag, required=True, max_length=5000)
    rationale = parse_string(data.get("rationale"), "rationale", bag, max_length=5000)
    action_plan = parse_string(data.get("action_plan"), "action_plan", bag, max_length=5000)
    status = parse_choice(data.get("status") or "approved", "status", bag, DECISION_STATUSES)
    decided_at = parse_datetime(data.get("decided_at"), "decided_at", bag)
    task = _related_task(project, data.get("related_task_id"), bag)
    bag.raise_if_any()
    decision = Decision(
        project_id=project.id,
        related_task_id=task.id if task else None,
        title=title,
        context=context,
        decision_text=decision_text,
        rationale=rationale,
        action_plan=action_plan,
        status=status,
        decided_by=user.id,
        decided_at=decided_at or datetime.now(timezone.utc),
    )
    db.session.add(decision)
    log_action("decision.created", "decision", decision.id, project.id, {"title": title})
    db.session.commit()
    return created(decision.to_dict())


@api_bp.patch("/decisions/<uuid:decision_id>")
def update_decision(decision_id):
    user = require_user()
    decision = db.session.get(Decision, decision_id)
    if decision is None:
        raise not_found("Décision")
    _get_project(decision.project_id, user, manage=True)
    data = get_payload(request.get_json(silent=True))
    bag = ValidationBag()
    if "title" in data:
        decision.title = parse_string(data["title"], "title", bag, required=True, max_length=180)
    if "context" in data:
        decision.context = parse_string(data["context"], "context", bag, max_length=5000, allow_blank=True)
    if "decision_text" in data:
        decision.decision_text = parse_string(data["decision_text"], "decision_text", bag, required=True, max_length=5000)
    if "rationale" in data:
        decision.rationale = parse_string(data["rationale"], "rationale", bag, max_length=5000, allow_blank=True)
    if "action_plan" in data:
        decision.action_plan = parse_string(data["action_plan"], "action_plan", bag, max_length=5000, allow_blank=True)
    if "status" in data:
        decision.status = parse_choice(data["status"], "status", bag, DECISION_STATUSES)
    if "decided_at" in data:
        decision.decided_at = parse_datetime(data["decided_at"], "decided_at", bag) or decision.decided_at
    if "related_task_id" in data:
        task = _related_task(decision.project_id, data["related_task_id"], bag)
        decision.related_task_id = task.id if task else None
    bag.raise_if_any()
    log_action("decision.updated", "decision", decision.id, decision.project_id, {"status": decision.status})
    db.session.commit()
    return ok(decision.to_dict())

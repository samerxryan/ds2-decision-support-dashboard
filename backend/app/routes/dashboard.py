"""Tableau de bord, Gantt/PERT, synthèse et métadonnées."""
from datetime import date

from flask import request

from ..extensions import db
from ..models import Project, QualityCheck
from ..services.metrics_service import compute_metrics
from ..services.permissions import accessible_projects_query, require_user, get_project_or_403
from ..services.schedule_service import build_gantt, compute_cpm, project_tasks
from ..utils.enums import (
    DECISION_STATUSES,
    DECISION_STATUS_LABELS,
    DEPENDENCY_LABELS,
    DEPENDENCY_TYPES,
    METHODOLOGIES,
    METHODOLOGY_LABELS,
    PRIORITIES,
    PRIORITY_LABELS,
    PROJECT_ROLES,
    PROJECT_ROLE_LABELS,
    PROJECT_STATUS_LABELS,
    PROJECT_STATUSES,
    QUALITY_RESULT_LABELS,
    QUALITY_RESULTS,
    RISK_STATUS_LABELS,
    RISK_STATUSES,
    ROLE_LABELS,
    ROLES,
    TASK_STATUS_LABELS,
    TASK_STATUSES,
)
from ..utils.responses import ok
from .api import api_bp


@api_bp.get("/meta/enums")
def meta_enums():
    require_user()
    return ok(
        {
            "project_statuses": PROJECT_STATUSES,
            "project_status_labels": PROJECT_STATUS_LABELS,
            "task_statuses": TASK_STATUSES,
            "task_status_labels": TASK_STATUS_LABELS,
            "priorities": PRIORITIES,
            "priority_labels": PRIORITY_LABELS,
            "methodologies": METHODOLOGIES,
            "methodology_labels": METHODOLOGY_LABELS,
            "dependency_types": DEPENDENCY_TYPES,
            "dependency_labels": DEPENDENCY_LABELS,
            "roles": ROLES,
            "role_labels": ROLE_LABELS,
            "project_roles": PROJECT_ROLES,
            "project_role_labels": PROJECT_ROLE_LABELS,
            "quality_results": QUALITY_RESULTS,
            "quality_result_labels": QUALITY_RESULT_LABELS,
            "risk_statuses": RISK_STATUSES,
            "risk_status_labels": RISK_STATUS_LABELS,
            "decision_statuses": DECISION_STATUSES,
            "decision_status_labels": DECISION_STATUS_LABELS,
        }
    )


@api_bp.get("/projects/<uuid:project_id>/dashboard")
def project_dashboard(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user)
    metrics = compute_metrics(project)
    return ok(
        {
            "project": project.to_dict(with_counts=True),
            "metrics": metrics,
            "generated_at": metrics["generated_at"],
        }
    )


@api_bp.get("/projects/<uuid:project_id>/schedule/gantt")
def project_gantt(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user)
    return ok(build_gantt(project))


@api_bp.get("/projects/<uuid:project_id>/schedule/pert")
def project_pert(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user)
    return ok(compute_cpm(project))


@api_bp.get("/projects/<uuid:project_id>/report-summary")
def project_report_summary(project_id):
    user = require_user()
    project = get_project_or_403(project_id, user)
    metrics = compute_metrics(project)
    gantt = build_gantt(project)
    pert = compute_cpm(project)
    return ok(
        {
            "project": project.to_dict(with_counts=True),
            "metrics": metrics,
            "gantt": {
                "range_start": gantt["range_start"],
                "range_end": gantt["range_end"],
                "critical_task_ids": gantt["critical_task_ids"],
                "rows": gantt["rows"],
            },
            "pert": {
                "computable": pert["computable"],
                "critical_path": pert["critical_path"],
                "project_duration_days": pert["project_duration_days"],
                "missing_durations": pert["missing_durations"],
                "warnings": pert["warnings"],
            },
            "phases": metrics["phases"],
            "decisions": metrics["decisions"]["items"],
            "risks": metrics["risks"]["items"],
            "generated_at": metrics["generated_at"],
        }
    )


@api_bp.get("/dashboard")
def global_dashboard():
    user = require_user()
    query = accessible_projects_query(user).filter(Project.archived_at.is_(None))
    status = request.args.get("status")
    if status:
        query = query.filter(Project.status == status)
    projects = query.order_by(Project.updated_at.desc()).all()

    project_cards = []
    totals = {
        "tasks": 0,
        "done": 0,
        "late": 0,
        "blocked": 0,
        "quality_passed": 0,
        "quality_failed": 0,
        "planned_cost": 0.0,
        "actual_cost": 0.0,
        "planned_known": False,
        "actual_known": False,
        "progress_weighted_sum": 0.0,
        "progress_weight_sum": 0.0,
        "alerts": 0,
    }

    for project in projects:
        metrics = compute_metrics(project)
        tasks = project_tasks(project)
        for task in tasks:
            weight = task.estimated_duration_days or 1
            totals["progress_weighted_sum"] += float(task.progress or 0) * weight
            totals["progress_weight_sum"] += weight
        totals["tasks"] += len(tasks)
        totals["done"] += metrics["progress"]["done_tasks"]
        totals["late"] += metrics["late_tasks"]["count"]
        totals["blocked"] += metrics["blocked"]["count"]
        totals["quality_passed"] += metrics["quality"]["passed"]
        totals["quality_failed"] += metrics["quality"]["failed"]
        if metrics["budget"]["planned_total"] is not None:
            totals["planned_known"] = True
            totals["planned_cost"] += metrics["budget"]["planned_total"]
        if metrics["budget"]["actual_total"] is not None:
            totals["actual_known"] = True
            totals["actual_cost"] += metrics["budget"]["actual_total"]
        totals["alerts"] += sum(1 for alert in metrics["alerts"] if alert["level"] in ("danger", "warning"))
        project_cards.append(
            {
                "project": project.to_dict(with_counts=True),
                "progress": metrics["progress"]["value"],
                "tasks": len(tasks),
                "done_tasks": metrics["progress"]["done_tasks"],
                "late_tasks": metrics["late_tasks"]["count"],
                "blocked_tasks": metrics["blocked"]["count"],
                "status_counts": {
                    "todo": sum(1 for t in tasks if t.status == "todo"),
                    "in_progress": sum(1 for t in tasks if t.status == "in_progress"),
                    "blocked": sum(1 for t in tasks if t.status == "blocked"),
                    "done": sum(1 for t in tasks if t.status == "done"),
                },
                "quality_rate": metrics["quality"]["rate"],
                "budget_consumption": metrics["budget"]["consumption_percent"],
                "budget_variance": metrics["budget"]["variance"],
                "budget": metrics["budget"]["budget"],
                "actual_total": metrics["budget"]["actual_total"],
                "alerts": metrics["alerts"],
            }
        )

    quality_checks = (
        QualityCheck.query.filter(QualityCheck.project_id.in_([project.id for project in projects])).all()
        if projects
        else []
    )
    quality_passed = sum(1 for check in quality_checks if check.result == "passed")
    quality_failed = sum(1 for check in quality_checks if check.result == "failed")

    return ok(
        {
            "generated_at": date.today().isoformat(),
            "summary": {
                "project_count": len(projects),
                "active_projects": sum(1 for p in projects if p.status == "in_progress"),
                "task_count": totals["tasks"],
                "done_tasks": totals["done"],
                "late_tasks": totals["late"],
                "blocked_tasks": totals["blocked"],
                "progress": round(
                    totals["progress_weighted_sum"] / totals["progress_weight_sum"], 2
                )
                if totals["progress_weight_sum"]
                else None,
                "planned_cost": totals["planned_cost"] if totals["planned_known"] else None,
                "actual_cost": totals["actual_cost"] if totals["actual_known"] else None,
                "quality_rate": round(quality_passed / (quality_passed + quality_failed) * 100, 2)
                if (quality_passed + quality_failed)
                else None,
                "alert_count": totals["alerts"],
            },
            "projects": project_cards,
            "formulas": {
                "progress": "Moyenne pondérée par durée estimée sur l'ensemble des tâches accessibles.",
                "quality_rate": "Contrôles réussis / (réussis + échoués) × 100.",
            },
        }
    )

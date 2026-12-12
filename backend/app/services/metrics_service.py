"""Indicateurs de pilotage et aide à la décision.

Chaque indicateur expose sa formule et sa source de données. Une valeur inconnue
est renvoyée à None (affichée « non renseigné »), jamais remplacée par zéro.
"""
from datetime import date, timedelta

from ..extensions import db
from ..models import CostEntry, Decision, QualityCheck, Risk
from .schedule_service import build_gantt, compute_cpm, project_tasks

FORMULAS = {
    "progress": "Somme(avancement_i × poids_i) / Somme(poids_i), poids = durée estimée si renseignée, sinon 1.",
    "late_tasks": "Tâches non terminées dont la date de fin prévue est antérieure à la date du jour.",
    "budget_variance": "Coût réel cumulé − coût prévu cumulé.",
    "budget_consumption": "Coût réel cumulé / budget du projet × 100 (si budget > 0).",
    "quality_rate": "Contrôles réussis / (réussis + échoués) × 100 ; les contrôles en attente sont exclus.",
    "blocked_tasks": "Nombre de tâches au statut « bloquée ».",
    "critical_tasks": "Tâches dont la marge totale est nulle dans le réseau PERT.",
}


def _cost_totals(project):
    planned_total = sum(float(task.planned_cost) for task in project_tasks(project) if task.planned_cost is not None)
    planned_known = any(task.planned_cost is not None for task in project_tasks(project))

    entry_total = db.session.query(db.func.coalesce(db.func.sum(CostEntry.amount), 0)).filter(
        CostEntry.project_id == project.id
    ).scalar()
    entry_count = db.session.query(db.func.count(CostEntry.id)).filter(
        CostEntry.project_id == project.id
    ).scalar()

    task_actual_total = sum(
        float(task.actual_cost) for task in project_tasks(project) if task.actual_cost is not None
    )
    task_actual_known = any(task.actual_cost is not None for task in project_tasks(project))

    if entry_count:
        actual_total = float(entry_total)
        source = "cost_entries"
    elif task_actual_known:
        actual_total = task_actual_total
        source = "task_actual_cost"
    else:
        actual_total = None
        source = None

    return {
        "planned_total": planned_total if planned_known else None,
        "actual_total": actual_total,
        "actual_source": source,
        "budget": float(project.budget) if project.budget is not None else None,
    }


def compute_metrics(project, reference_date=None):
    reference_date = reference_date or date.today()
    tasks = project_tasks(project)
    total_tasks = len(tasks)

    weights = []
    for task in tasks:
        weight = task.estimated_duration_days if task.estimated_duration_days else 1
        progress = float(task.progress) if task.progress is not None else 0.0
        weights.append((progress, weight))
    weight_sum = sum(weight for _, weight in weights)
    progress = round(sum(value * weight for value, weight in weights) / weight_sum, 2) if weight_sum else None

    done_tasks = [task for task in tasks if task.status == "done"]
    blocked_tasks = [task for task in tasks if task.status == "blocked"]
    late_tasks = [
        task
        for task in tasks
        if task.status != "done" and task.planned_end is not None and task.planned_end < reference_date
    ]
    upcoming = [
        task
        for task in tasks
        if task.status != "done"
        and task.planned_end is not None
        and reference_date <= task.planned_end <= reference_date + timedelta(days=7)
    ]

    costs = _cost_totals(project)
    variance = None
    if costs["actual_total"] is not None and costs["planned_total"] is not None:
        variance = round(costs["actual_total"] - costs["planned_total"], 2)
    consumption = None
    if costs["actual_total"] is not None and costs["budget"]:
        consumption = round(costs["actual_total"] / costs["budget"] * 100, 2)

    quality_checks = QualityCheck.query.filter(QualityCheck.project_id == project.id).all()
    passed = sum(1 for item in quality_checks if item.result == "passed")
    failed = sum(1 for item in quality_checks if item.result == "failed")
    pending = sum(1 for item in quality_checks if item.result == "pending")
    quality_rate = round(passed / (passed + failed) * 100, 2) if (passed + failed) else None

    risks = Risk.query.filter(Risk.project_id == project.id).all()
    open_risks = [risk for risk in risks if risk.status == "open"]
    max_severity = max((risk.severity() for risk in risks if risk.severity() is not None), default=None)
    decisions = (
        Decision.query.filter(Decision.project_id == project.id)
        .order_by(Decision.decided_at.desc())
        .all()
    )

    cpm = compute_cpm(project)
    critical_tasks = [task for task in tasks if str(task.id) in set(cpm["critical_task_ids"])]

    phases = []
    for phase in sorted(project.phases, key=lambda p: p.sequence_order):
        phase_tasks = phase.tasks
        phase_weight = sum((t.estimated_duration_days or 1) for t in phase_tasks)
        phase_progress = (
            round(
                sum((float(t.progress or 0) * (t.estimated_duration_days or 1)) for t in phase_tasks)
                / phase_weight,
                2,
            )
            if phase_weight
            else None
        )
        phases.append(
            {
                "id": str(phase.id),
                "name": phase.name,
                "sequence_order": phase.sequence_order,
                "status": phase.status,
                "task_count": len(phase_tasks),
                "done_count": sum(1 for t in phase_tasks if t.status == "done"),
                "late_count": sum(1 for t in phase_tasks if t in late_tasks),
                "blocked_count": sum(1 for t in phase_tasks if t.status == "blocked"),
                "progress": phase_progress,
                "start_date": phase.start_date.isoformat() if phase.start_date else None,
                "end_date": phase.end_date.isoformat() if phase.end_date else None,
            }
        )

    alerts = _build_alerts(
        project, late_tasks, blocked_tasks, costs, variance, consumption, quality_rate, open_risks, reference_date
    )

    return {
        "project_id": str(project.id),
        "generated_at": reference_date.isoformat(),
        "progress": {
            "value": progress,
            "formula": FORMULAS["progress"],
            "done_tasks": len(done_tasks),
            "total_tasks": total_tasks,
        },
        "late_tasks": {
            "count": len(late_tasks),
            "formula": FORMULAS["late_tasks"],
            "items": [
                {
                    "id": str(task.id),
                    "title": task.title,
                    "planned_end": task.planned_end.isoformat(),
                    "days_late": (reference_date - task.planned_end).days,
                    "status": task.status,
                }
                for task in sorted(late_tasks, key=lambda t: t.planned_end)
            ],
        },
        "upcoming_tasks": {
            "count": len(upcoming),
            "items": [
                {
                    "id": str(task.id),
                    "title": task.title,
                    "planned_end": task.planned_end.isoformat(),
                    "progress": float(task.progress or 0),
                    "status": task.status,
                }
                for task in sorted(upcoming, key=lambda t: t.planned_end)
            ],
        },
        "budget": {
            "planned_total": costs["planned_total"],
            "actual_total": costs["actual_total"],
            "actual_source": costs["actual_source"],
            "budget": costs["budget"],
            "currency": project.currency,
            "variance": variance,
            "consumption_percent": consumption,
            "formula_variance": FORMULAS["budget_variance"],
            "formula_consumption": FORMULAS["budget_consumption"],
        },
        "quality": {
            "passed": passed,
            "failed": failed,
            "pending": pending,
            "rate": quality_rate,
            "formula": FORMULAS["quality_rate"],
            "total_checks": len(quality_checks),
        },
        "blocked": {
            "count": len(blocked_tasks),
            "formula": FORMULAS["blocked_tasks"],
            "items": [{"id": str(task.id), "title": task.title} for task in blocked_tasks],
        },
        "risks": {
            "open_count": len(open_risks),
            "total_count": len(risks),
            "max_severity": max_severity,
            "items": [risk.to_dict() for risk in risks],
        },
        "decisions": {
            "count": len(decisions),
            "last": decisions[0].to_dict() if decisions else None,
            "items": [decision.to_dict() for decision in decisions[:5]],
        },
        "critical_tasks": {
            "count": len(critical_tasks),
            "computable": cpm["computable"],
            "formula": FORMULAS["critical_tasks"],
            "items": [
                {"id": str(task.id), "title": task.title, "status": task.status}
                for task in critical_tasks
            ],
        },
        "phases": phases,
        "alerts": alerts,
        "assumptions": [
            "Jour calendaire utilisé pour les écarts et les durées.",
            "Coût réel : somme des dépenses saisies ; à défaut, somme des coûts réels des tâches.",
        ],
    }


def _build_alerts(project, late_tasks, blocked_tasks, costs, variance, consumption, quality_rate, open_risks, reference_date):
    alerts = []
    if late_tasks:
        worst = max((reference_date - task.planned_end).days for task in late_tasks)
        alerts.append(
            {
                "level": "danger",
                "code": "LATE_TASKS",
                "title": f"{len(late_tasks)} tâche(s) en retard",
                "message": f"Le retard maximal atteint {worst} jour(s).",
                "recommendation": "Arbitrer les priorités, replanifier les tâches concernées et réaffecter des ressources si nécessaire.",
            }
        )
    if blocked_tasks:
        alerts.append(
            {
                "level": "danger",
                "code": "BLOCKED_TASKS",
                "title": f"{len(blocked_tasks)} tâche(s) bloquée(s)",
                "message": "Des tâches bloquées freinent les dépendances aval.",
                "recommendation": "Identifier le blocage, désigner un responsable et fixer une échéance de résolution.",
            }
        )
    if consumption is not None and consumption > 100:
        alerts.append(
            {
                "level": "danger",
                "code": "BUDGET_OVERRUN",
                "title": "Dépassement budgétaire",
                "message": f"La consommation atteint {consumption:.1f} % du budget.",
                "recommendation": "Geler les dépenses non critiques ou demander un avenant budgétaire.",
            }
        )
    elif consumption is not None and consumption >= 80:
        alerts.append(
            {
                "level": "warning",
                "code": "BUDGET_WATCH",
                "title": "Budget sous surveillance",
                "message": f"{consumption:.1f} % du budget est déjà consommé.",
                "recommendation": "Contrôler les engagements restants avant de valider de nouvelles dépenses.",
            }
        )
    if variance is not None and variance > 0:
        alerts.append(
            {
                "level": "warning",
                "code": "COST_VARIANCE",
                "title": "Écart de coût positif",
                "message": f"Le coût réel dépasse le coût prévu de {variance:,.2f} {project.currency}.".replace(",", " "),
                "recommendation": "Analyser l'origine de l'écart et corriger l'estimation des tâches restantes.",
            }
        )
    if quality_rate is not None and quality_rate < 80:
        alerts.append(
            {
                "level": "warning",
                "code": "QUALITY_RISK",
                "title": "Qualité insuffisante",
                "message": f"Le taux de réussite des contrôles est de {quality_rate:.1f} %.",
                "recommendation": "Renforcer les contrôles et traiter les non-conformités avant la livraison.",
            }
        )
    if open_risks:
        high = [risk for risk in open_risks if (risk.severity() or 0) >= 15]
        alerts.append(
            {
                "level": "danger" if high else "warning",
                "code": "OPEN_RISKS",
                "title": f"{len(open_risks)} risque(s) ouvert(s)",
                "message": (
                    f"{len(high)} risque(s) de criticité élevée (probabilité × impact ≥ 15)."
                    if high
                    else "Des risques ouverts doivent être suivis."
                ),
                "recommendation": "Mettre à jour les plans de mitigation et nommer un responsable pour chaque risque.",
            }
        )
    if not alerts:
        alerts.append(
            {
                "level": "info",
                "code": "NO_ALERT",
                "title": "Aucune alerte majeure",
                "message": "Les indicateurs disponibles ne signalent pas d'écart critique.",
                "recommendation": "Poursuivre le suivi régulier du triangle coûts / délais / qualité.",
            }
        )
    return alerts

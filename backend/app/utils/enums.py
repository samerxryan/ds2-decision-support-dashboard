"""Constantes métier et énumérations partagées."""
from datetime import date

PROJECT_STATUSES = ("planned", "in_progress", "on_hold", "completed", "archived")
PROJECT_STATUS_LABELS = {
    "planned": "Planifié",
    "in_progress": "En cours",
    "on_hold": "En pause",
    "completed": "Terminé",
    "archived": "Archivé",
}

TASK_STATUSES = ("todo", "in_progress", "blocked", "done")
TASK_STATUS_LABELS = {
    "todo": "À faire",
    "in_progress": "En cours",
    "blocked": "Bloquée",
    "done": "Terminée",
}

PRIORITIES = ("low", "medium", "high", "critical")
PRIORITY_LABELS = {
    "low": "Basse",
    "medium": "Moyenne",
    "high": "Haute",
    "critical": "Critique",
}

METHODOLOGIES = ("sequential", "agile", "hybrid")
METHODOLOGY_LABELS = {
    "sequential": "Séquentielle (classique)",
    "agile": "Agile",
    "hybrid": "Hybride",
}

DEPENDENCY_TYPES = ("FS", "SS", "FF", "SF")
DEPENDENCY_LABELS = {
    "FS": "Fin → Début",
    "SS": "Début → Début",
    "FF": "Fin → Fin",
    "SF": "Début → Fin",
}

ROLES = ("admin", "project_manager", "team_member", "viewer")
ROLE_LABELS = {
    "admin": "Administrateur",
    "project_manager": "Chef de projet",
    "team_member": "Membre d'équipe",
    "viewer": "Lecteur / MOA",
}

PROJECT_ROLES = ("manager", "contributor", "viewer")
PROJECT_ROLE_LABELS = {
    "manager": "Responsable",
    "contributor": "Contributeur",
    "viewer": "Observateur",
}

QUALITY_RESULTS = ("passed", "failed", "pending")
QUALITY_RESULT_LABELS = {
    "passed": "Réussi",
    "failed": "Échoué",
    "pending": "En attente",
}

RISK_STATUSES = ("open", "mitigated", "closed")
RISK_STATUS_LABELS = {
    "open": "Ouvert",
    "mitigated": "Atténué",
    "closed": "Clôturé",
}

DECISION_STATUSES = ("proposed", "approved", "rejected", "implemented")
DECISION_STATUS_LABELS = {
    "proposed": "Proposée",
    "approved": "Approuvée",
    "rejected": "Refusée",
    "implemented": "Mise en œuvre",
}


def today() -> date:
    return date.today()

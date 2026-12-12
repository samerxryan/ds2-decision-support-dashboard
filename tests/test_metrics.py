"""Indicateurs de pilotage : avancement, retards, budget, qualité, alertes."""
from support import create_phase, create_project, create_task, iso


def _metrics(client, project_id):
    response = client.get(f"/projects/{project_id}/dashboard")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["metrics"]


def _project(chef, name="Projet indicateurs", **overrides):
    project = create_project(chef, name, **overrides)
    phase = create_phase(chef, project["id"])
    return project, phase


def test_progress_is_weighted_by_estimated_duration(chef):
    project, phase = _project(chef, budget="1000")
    create_task(chef, phase["id"], "Longue", progress=100, estimated_duration_days=4)
    create_task(chef, phase["id"], "Courte", progress=0, estimated_duration_days=6)

    metrics = _metrics(chef, project["id"])
    assert metrics["progress"]["value"] == 40.0
    assert metrics["progress"]["done_tasks"] == 1
    assert metrics["progress"]["total_tasks"] == 2
    assert "poids" in metrics["progress"]["formula"]


def test_progress_is_none_without_tasks(chef):
    project, _phase = _project(chef, "Projet vide")
    metrics = _metrics(chef, project["id"])
    assert metrics["progress"]["value"] is None
    assert metrics["quality"]["rate"] is None
    assert metrics["budget"]["actual_total"] is None
    assert metrics["alerts"][0]["code"] == "NO_ALERT"


def test_late_and_blocked_tasks_are_detected(chef):
    project, phase = _project(chef, "Projet en retard")
    create_task(
        chef,
        phase["id"],
        "En retard",
        status="todo",
        progress=0,
        planned_start=iso(-10),
        planned_end=iso(-3),
        estimated_duration_days=7,
    )
    create_task(chef, phase["id"], "Bloquée", status="blocked", progress=20)

    metrics = _metrics(chef, project["id"])
    assert metrics["late_tasks"]["count"] == 1
    assert metrics["late_tasks"]["items"][0]["days_late"] == 3
    assert metrics["blocked"]["count"] == 1

    codes = {alert["code"] for alert in metrics["alerts"]}
    assert {"LATE_TASKS", "BLOCKED_TASKS"} <= codes
    late_alert = next(alert for alert in metrics["alerts"] if alert["code"] == "LATE_TASKS")
    assert late_alert["level"] == "danger"
    assert late_alert["recommendation"]


def test_upcoming_tasks_are_listed_for_the_next_week(chef):
    project, phase = _project(chef, "Projet échéances")
    create_task(
        chef,
        phase["id"],
        "Bientôt",
        status="in_progress",
        progress=30,
        planned_end=iso(4),
        estimated_duration_days=2,
    )
    create_task(chef, phase["id"], "Plus tard", planned_end=iso(30), estimated_duration_days=2)

    metrics = _metrics(chef, project["id"])
    assert metrics["upcoming_tasks"]["count"] == 1
    assert metrics["upcoming_tasks"]["items"][0]["title"] == "Bientôt"


def test_budget_totals_come_from_cost_entries(chef):
    project, phase = _project(chef, "Projet budget", budget="1000")
    create_task(chef, phase["id"], "Tâche", planned_cost="300", estimated_duration_days=5)
    chef.post(
        f"/projects/{project['id']}/costs",
        json={"label": "Prestation", "amount": "150", "entry_date": iso(-2), "category": "services"},
    )
    chef.post(
        f"/projects/{project['id']}/costs",
        json={"label": "Licence", "amount": "50", "entry_date": iso(-1), "category": "logiciels"},
    )

    budget = _metrics(chef, project["id"])["budget"]
    assert budget["planned_total"] == 300.0
    assert budget["actual_total"] == 200.0
    assert budget["actual_source"] == "cost_entries"
    assert budget["variance"] == -100.0
    assert budget["consumption_percent"] == 20.0
    assert "budget" in budget["formula_consumption"].lower()


def test_budget_falls_back_to_task_actual_cost(chef):
    project, phase = _project(chef, "Projet repli", budget="500")
    create_task(chef, phase["id"], "Tâche", actual_cost="250", planned_cost="200", estimated_duration_days=3)

    budget = _metrics(chef, project["id"])["budget"]
    assert budget["actual_total"] == 250.0
    assert budget["actual_source"] == "task_actual_cost"
    assert budget["variance"] == 50.0


def test_budget_overrun_raises_danger_alert(chef):
    project, phase = _project(chef, "Projet dépassement", budget="100")
    create_task(chef, phase["id"], "Tâche", planned_cost="80", estimated_duration_days=2)
    chef.post(
        f"/projects/{project['id']}/costs",
        json={"label": "Dépense", "amount": "150", "entry_date": iso(0)},
    )
    metrics = _metrics(chef, project["id"])
    alert = next(item for item in metrics["alerts"] if item["code"] == "BUDGET_OVERRUN")
    assert alert["level"] == "danger"
    assert metrics["budget"]["consumption_percent"] == 150.0


def test_quality_rate_excludes_pending_checks(chef):
    project, _phase = _project(chef, "Projet qualité")
    for title, result in (("Contrôle A", "passed"), ("Contrôle B", "failed"), ("Contrôle C", "pending")):
        response = chef.post(f"/projects/{project['id']}/quality-checks", json={"title": title, "result": result})
        assert response.status_code == 201

    quality = _metrics(chef, project["id"])["quality"]
    assert (quality["passed"], quality["failed"], quality["pending"]) == (1, 1, 1)
    assert quality["rate"] == 50.0
    assert quality["total_checks"] == 3


def test_risks_and_decisions_feed_the_dashboard(chef):
    project, _phase = _project(chef, "Projet risques")
    risk = chef.post(
        f"/projects/{project['id']}/risks",
        json={"title": "Fournisseur indisponible", "probability": 4, "impact": 5, "status": "open"},
    ).get_json()
    assert risk["severity"] == 20

    chef.post(
        f"/projects/{project['id']}/decisions",
        json={"title": "Plan de repli", "decision_text": "Activer le fournisseur secondaire"},
    )

    metrics = _metrics(chef, project["id"])
    assert metrics["risks"]["open_count"] == 1
    assert metrics["risks"]["max_severity"] == 20
    assert metrics["decisions"]["count"] == 1
    assert metrics["decisions"]["last"]["title"] == "Plan de repli"
    assert any(alert["code"] == "OPEN_RISKS" and alert["level"] == "danger" for alert in metrics["alerts"])


def test_critical_tasks_match_the_pert_network(chef):
    project, phase = _project(chef, "Projet critique")
    a = create_task(chef, phase["id"], "A", estimated_duration_days=3)
    b = create_task(chef, phase["id"], "B", estimated_duration_days=2)
    chef.post(
        f"/tasks/{b['id']}/dependencies",
        json={"predecessor_task_id": a["id"], "dependency_type": "FS", "lag_days": 0},
    )

    metrics = _metrics(chef, project["id"])
    assert metrics["critical_tasks"]["computable"] is True
    assert metrics["critical_tasks"]["count"] == 2
    assert {item["id"] for item in metrics["critical_tasks"]["items"]} == {a["id"], b["id"]}


def test_global_dashboard_aggregates_projects(chef):
    first, phase_one = _project(chef, "Projet un", budget="1000", status="in_progress")
    create_task(chef, phase_one["id"], "T1", progress=100, estimated_duration_days=5, planned_cost="100")
    second, phase_two = _project(chef, "Projet deux", budget="2000", status="planned")
    create_task(chef, phase_two["id"], "T2", progress=0, estimated_duration_days=5, planned_cost="200")

    body = chef.get("/dashboard").get_json()
    summary = body["summary"]
    assert summary["project_count"] == 2
    assert summary["active_projects"] == 1
    assert summary["task_count"] == 2
    assert summary["done_tasks"] == 1
    assert summary["progress"] == 50.0
    assert summary["planned_cost"] == 300.0
    assert len(body["projects"]) == 2
    assert set(body["formulas"]) == {"progress", "quality_rate"}


def test_report_summary_contains_schedule_and_metrics(chef):
    project, phase = _project(chef, "Projet synthèse", budget="1000")
    task = create_task(chef, phase["id"], "Tâche", estimated_duration_days=4, planned_cost="400")

    body = chef.get(f"/projects/{project['id']}/report-summary").get_json()
    assert body["project"]["id"] == project["id"]
    assert body["metrics"]["progress"]["total_tasks"] == 1
    assert body["pert"]["computable"] is True
    assert body["pert"]["project_duration_days"] == 4
    assert body["gantt"]["rows"][0]["id"] == task["id"]
    assert "phases" in body and "decisions" in body and "risks" in body
    assert body["generated_at"]

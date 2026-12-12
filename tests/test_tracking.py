"""Suivi : coûts, contrôles qualité, risques, décisions et journal."""
from support import add_member, create_phase, create_project, create_task, iso


def _project(chef, name="Projet suivi", **overrides):
    project = create_project(chef, name, **overrides)
    phase = create_phase(chef, project["id"])
    return project, phase


def test_cost_entry_crud_and_validation(chef, membre, baseline):
    project, phase = _project(chef, "Projet coûts", budget="5000")
    task = create_task(chef, phase["id"], "Tâche coûtée")

    response = chef.post(
        f"/projects/{project['id']}/costs",
        json={"label": "Prestation", "amount": "1200.50", "entry_date": iso(-1), "category": "services", "task_id": task["id"]},
    )
    assert response.status_code == 201, response.get_json()
    entry = response.get_json()
    assert entry["amount"] == 1200.5
    assert entry["task_title"] == "Tâche coûtée"
    assert entry["created_by_name"] == "Chef Test"

    listing = chef.get(f"/projects/{project['id']}/costs").get_json()["data"]
    assert len(listing) == 1

    missing = chef.post(f"/projects/{project['id']}/costs", json={"amount": "10", "entry_date": iso(0)})
    assert missing.status_code == 422
    assert "label" in missing.get_json()["error"]["details"]

    negative = chef.post(
        f"/projects/{project['id']}/costs",
        json={"label": "Négatif", "amount": "-5", "entry_date": iso(0)},
    )
    assert negative.status_code == 422
    assert "amount" in negative.get_json()["error"]["details"]

    no_date = chef.post(f"/projects/{project['id']}/costs", json={"label": "Sans date", "amount": "10"})
    assert no_date.status_code == 422
    assert "entry_date" in no_date.get_json()["error"]["details"]

    add_member(chef, project["id"], baseline["membre"]["id"], "contributor")
    assert membre.post(
        f"/projects/{project['id']}/costs",
        json={"label": "Interdit", "amount": "10", "entry_date": iso(0)},
    ).status_code == 403
    assert membre.get(f"/projects/{project['id']}/costs").status_code == 200


def test_cost_task_must_belong_to_the_project(chef):
    project, _phase = _project(chef, "Projet coûts A")
    other_project, other_phase = _project(chef, "Projet coûts B")
    foreign_task = create_task(chef, other_phase["id"], "Étrangère")

    response = chef.post(
        f"/projects/{project['id']}/costs",
        json={"label": "Croisé", "amount": "10", "entry_date": iso(0), "task_id": foreign_task["id"]},
    )
    assert response.status_code == 422
    assert "task_id" in response.get_json()["error"]["details"]


def test_quality_check_lifecycle(chef, membre, baseline):
    project, phase = _project(chef, "Projet qualité")
    task = create_task(chef, phase["id"], "Livrable")
    add_member(chef, project["id"], baseline["membre"]["id"], "contributor")

    created = membre.post(
        f"/projects/{project['id']}/quality-checks",
        json={"title": "Recette livrable", "criteria": "Conforme au cahier des charges", "task_id": task["id"]},
    )
    assert created.status_code == 201
    check = created.get_json()
    assert check["result"] == "pending"
    assert check["checked_at"] is None

    updated = membre.patch(f"/quality-checks/{check['id']}", json={"result": "passed", "notes": "Validé"})
    assert updated.status_code == 200
    body = updated.get_json()
    assert body["result"] == "passed"
    assert body["checked_at"] is not None
    assert body["checked_by_name"] == "Membre Test"

    invalid = membre.patch(f"/quality-checks/{check['id']}", json={"result": "peut-être"})
    assert invalid.status_code == 422

    assert membre.patch("/quality-checks/11111111-1111-1111-1111-111111111111", json={"result": "passed"}).status_code == 404


def test_risk_severity_and_permissions(chef, membre, baseline):
    project, _phase = _project(chef, "Projet risques")
    add_member(chef, project["id"], baseline["membre"]["id"], "contributor")

    created = membre.post(
        f"/projects/{project['id']}/risks",
        json={
            "title": "Retard fournisseur",
            "description": "Livraison incertaine",
            "probability": 4,
            "impact": 5,
            "owner_id": baseline["membre"]["id"],
        },
    )
    assert created.status_code == 201
    risk = created.get_json()
    assert risk["severity"] == 20
    assert risk["status"] == "open"
    assert risk["owner_name"] == "Membre Test"

    invalid = membre.post(
        f"/projects/{project['id']}/risks",
        json={"title": "Hors bornes", "probability": 6, "impact": 2},
    )
    assert invalid.status_code == 422
    assert "probability" in invalid.get_json()["error"]["details"]

    # Le contributeur ne peut pas modifier un risque existant ; le manager oui.
    assert membre.patch(f"/risks/{risk['id']}", json={"status": "mitigated"}).status_code == 403
    updated = chef.patch(f"/risks/{risk['id']}", json={"status": "mitigated", "mitigation_plan": "Double sourcing"})
    assert updated.status_code == 200
    assert updated.get_json()["status"] == "mitigated"
    assert updated.get_json()["mitigation_plan"] == "Double sourcing"


def test_decision_requires_manager(chef, membre, baseline):
    project, phase = _project(chef, "Projet décisions")
    task = create_task(chef, phase["id"], "Tâche liée")
    add_member(chef, project["id"], baseline["membre"]["id"], "contributor")

    payload = {"title": "Choix technique", "decision_text": "Adopter PostgreSQL"}
    assert membre.post(f"/projects/{project['id']}/decisions", json=payload).status_code == 403

    created = chef.post(
        f"/projects/{project['id']}/decisions",
        json={**payload, "related_task_id": task["id"], "status": "approved", "context": "Besoins transactionnels"},
    )
    assert created.status_code == 201
    decision = created.get_json()
    assert decision["status"] == "approved"
    assert decision["related_task_title"] == "Tâche liée"
    assert decision["decided_at"] is not None
    assert decision["decided_by_name"] == "Chef Test"

    missing_text = chef.post(f"/projects/{project['id']}/decisions", json={"title": "Incomplet"})
    assert missing_text.status_code == 422
    assert "decision_text" in missing_text.get_json()["error"]["details"]

    updated = chef.patch(f"/decisions/{decision['id']}", json={"status": "implemented"})
    assert updated.status_code == 200
    assert updated.get_json()["status"] == "implemented"
    assert membre.patch(f"/decisions/{decision['id']}", json={"status": "rejected"}).status_code == 403


def test_activity_log_records_project_changes(chef):
    project, phase = _project(chef, "Projet journal")
    create_task(chef, phase["id"], "Tâche journalisée")
    chef.post(
        f"/projects/{project['id']}/costs",
        json={"label": "Dépense", "amount": "100", "entry_date": iso(0)},
    )

    logs = chef.get(f"/projects/{project['id']}/activity").get_json()["data"]
    actions = {entry["action"] for entry in logs}
    assert {"project.created", "phase.created", "task.created", "cost.created"} <= actions
    assert all(entry["actor_name"] == "Chef Test" for entry in logs)
    assert logs[0]["created_at"]

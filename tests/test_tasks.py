"""Phases, tâches, dépendances et affectations."""
from support import add_dependency, add_member, assign, create_phase, create_project, create_task, iso


def _project_with_phase(chef, name="Projet planifié"):
    project = create_project(chef, name)
    phase = create_phase(chef, project["id"])
    return project, phase


def test_create_phase_assigns_incrementing_order(chef):
    project = create_project(chef, "Projet phases")
    first = create_phase(chef, project["id"], "Cadrage")
    second = create_phase(chef, project["id"], "Réalisation")
    assert first["sequence_order"] == 1
    assert second["sequence_order"] == 2
    assert second["task_count"] == 0

    response = chef.post(
        f"/projects/{project['id']}/phases",
        json={"name": "Doublon", "sequence_order": 2},
    )
    assert response.status_code == 409, response.get_json()


def test_phase_dates_and_status_are_validated(chef):
    project = create_project(chef, "Projet validations")
    response = chef.post(
        f"/projects/{project['id']}/phases",
        json={"name": "Phase", "start_date": iso(10), "end_date": iso(1)},
    )
    assert response.status_code == 422
    assert "end_date" in response.get_json()["error"]["details"]

    response = chef.post(
        f"/projects/{project['id']}/phases",
        json={"name": "Phase", "status": "inconnu"},
    )
    assert response.status_code == 422
    assert "status" in response.get_json()["error"]["details"]


def test_phase_update_and_delete(chef):
    project, phase = _project_with_phase(chef)
    response = chef.patch(f"/phases/{phase['id']}", json={"name": "Phase renommée", "status": "completed"})
    assert response.status_code == 200
    assert response.get_json()["name"] == "Phase renommée"
    assert response.get_json()["status"] == "completed"

    assert chef.delete(f"/phases/{phase['id']}").status_code == 204
    assert chef.get(f"/projects/{project['id']}/phases").get_json()["data"] == []


def test_create_task_fills_defaults_and_derives_duration(chef):
    _project, phase = _project_with_phase(chef)
    response = chef.post(
        f"/phases/{phase['id']}/tasks",
        json={
            "title": "Analyse",
            "status": "todo",
            "priority": "high",
            "planned_start": iso(2),
            "planned_end": iso(7),
            "planned_cost": "500.50",
        },
    )
    assert response.status_code == 201
    task = response.get_json()
    assert task["progress"] == 0
    assert task["estimated_duration_days"] == 5
    assert task["planned_cost"] == 500.5
    assert task["phase_id"] == phase["id"]
    assert task["project_id"] == phase["project_id"]


def test_task_done_status_forces_progress_and_dates(chef):
    _project, phase = _project_with_phase(chef)
    task = create_task(chef, phase["id"], status="done", progress=12)
    assert task["progress"] == 100
    assert task["actual_start"] is not None
    assert task["actual_end"] is not None


def test_task_progress_update_applies_status_rules(chef):
    _project, phase = _project_with_phase(chef)
    task = create_task(chef, phase["id"])

    response = chef.patch(f"/tasks/{task['id']}/progress", json={"progress": 100})
    body = response.get_json()
    assert response.status_code == 200
    assert body["status"] == "done"
    assert body["actual_end"] is not None

    # Une tâche terminée reste à 100 % : pour repasser en cours, le statut doit être fourni.
    response = chef.patch(f"/tasks/{task['id']}/progress", json={"progress": 40})
    assert response.status_code == 200
    assert response.get_json()["status"] == "done"
    assert response.get_json()["progress"] == 100.0

    response = chef.patch(
        f"/tasks/{task['id']}/progress",
        json={"progress": 40, "status": "in_progress"},
    )
    assert response.status_code == 200
    assert response.get_json()["status"] == "in_progress"
    assert response.get_json()["progress"] == 40.0


def test_blocked_status_requires_a_reason(chef):
    _project, phase = _project_with_phase(chef)
    task = create_task(chef, phase["id"])

    body = chef.patch(f"/tasks/{task['id']}/progress", json={"status": "blocked"}).get_json()
    assert body["status"] == "blocked"
    assert body["blocked_reason"]

    body = chef.patch(
        f"/tasks/{task['id']}/progress",
        json={"status": "blocked", "blocked_reason": "Attente validation MOA"},
    ).get_json()
    assert body["blocked_reason"] == "Attente validation MOA"

    body = chef.patch(f"/tasks/{task['id']}/progress", json={"status": "in_progress"}).get_json()
    assert body["blocked_reason"] is None


def test_task_progress_requires_a_value(chef):
    _project, phase = _project_with_phase(chef)
    task = create_task(chef, phase["id"])
    response = chef.patch(f"/tasks/{task['id']}/progress", json={})
    assert response.status_code == 422
    assert "progress" in response.get_json()["error"]["details"]


def test_task_detail_exposes_dependencies_and_candidates(chef):
    _project, phase = _project_with_phase(chef)
    first = create_task(chef, phase["id"], "Tâche A")
    second = create_task(chef, phase["id"], "Tâche B")
    add_dependency(chef, second["id"], first["id"])

    detail = chef.get(f"/tasks/{second['id']}").get_json()
    assert detail["dependencies"][0]["predecessor_task_id"] == first["id"]
    assert any(item["id"] == first["id"] for item in detail["available_predecessors"])
    assert all(item["id"] != second["id"] for item in detail["available_predecessors"])


def test_dependency_rules(chef, outsider, baseline):
    project, phase = _project_with_phase(chef)
    a = create_task(chef, phase["id"], "A")
    b = create_task(chef, phase["id"], "B")

    dependency = add_dependency(chef, b["id"], a["id"], "SS", 2)
    assert dependency["dependency_type"] == "SS"
    assert dependency["lag_days"] == 2

    add_dependency(chef, b["id"], a["id"], expect=409)
    add_dependency(chef, a["id"], a["id"], expect=422)
    add_dependency(chef, a["id"], b["id"], expect=409)  # cycle A -> B -> A

    other_project, other_phase = _project_with_phase(chef, "Autre projet")
    foreign = create_task(chef, other_phase["id"], "Étrangère")
    add_dependency(chef, b["id"], foreign["id"], expect=422)

    # Suppression bloquée tant que des dépendances existent.
    assert chef.delete(f"/tasks/{a['id']}").status_code == 409
    dep_id = dependency["id"]
    assert chef.delete(f"/tasks/{b['id']}/dependencies/{dep_id}").status_code == 204
    assert chef.delete(f"/tasks/{a['id']}").status_code == 204


def test_assignments_require_project_membership(chef, membre, baseline):
    project, phase = _project_with_phase(chef, "Projet affectations")
    task = create_task(chef, phase["id"])

    response = assign(chef, task["id"], baseline["membre"]["id"], expect=422)
    assert response.get_json()["error"]["code"] == "NOT_PROJECT_MEMBER"

    add_member(chef, project["id"], baseline["membre"]["id"], "contributor")
    assignment = assign(chef, task["id"], baseline["membre"]["id"], 60)
    assert assignment["allocation_percent"] == 60.0

    duplicate = assign(chef, task["id"], baseline["membre"]["id"], expect=409)
    assert duplicate.get_json()["error"]["code"] == "CONFLICT"

    response = assign(chef, task["id"], baseline["membre"]["id"], 150, expect=422)
    assert "allocation_percent" in response.get_json()["error"]["details"]

    listing = chef.get(f"/tasks/{task['id']}/assignments").get_json()["data"]
    assert len(listing) == 1
    assert listing[0]["user_id"] == baseline["membre"]["id"]

    assert chef.delete(f"/tasks/{task['id']}/assignments/{assignment['id']}").status_code == 204
    assert membre.get(f"/tasks/{task['id']}/assignments").get_json()["data"] == []


def test_task_requires_title_and_known_phase(chef):
    _project, phase = _project_with_phase(chef)
    response = chef.post(f"/phases/{phase['id']}/tasks", json={"title": " "})
    assert response.status_code == 422
    assert "title" in response.get_json()["error"]["details"]

    response = chef.post(
        "/phases/11111111-1111-1111-1111-111111111111/tasks",
        json={"title": "Tâche"},
    )
    assert response.status_code == 404

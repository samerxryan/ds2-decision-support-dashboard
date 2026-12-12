"""Constructeurs de données pour les tests d'API."""
from datetime import date, timedelta


def iso(offset=0):
    return (date.today() + timedelta(days=offset)).isoformat()


def project_payload(name="Projet de test", **overrides):
    payload = {
        "name": name,
        "description": "Projet créé par la suite de tests.",
        "methodology": "sequential",
        "status": "in_progress",
        "start_date": iso(0),
        "end_date": iso(60),
        "budget": "10000",
        "currency": "TND",
    }
    payload.update(overrides)
    return payload


def create_project(client, name="Projet de test", expect=201, **overrides):
    response = client.post("/projects", json=project_payload(name, **overrides))
    assert response.status_code == expect, response.get_json()
    return response.get_json() if expect == 201 else response


def create_phase(client, project_id, name="Phase 1", expect=201, **overrides):
    payload = {"name": name, "start_date": iso(0), "end_date": iso(20), "status": "in_progress"}
    payload.update(overrides)
    response = client.post(f"/projects/{project_id}/phases", json=payload)
    assert response.status_code == expect, response.get_json()
    return response.get_json() if expect == 201 else response


def create_task(client, phase_id, title="Tâche 1", expect=201, **overrides):
    payload = {
        "title": title,
        "status": "todo",
        "priority": "medium",
        "progress": 0,
        "planned_start": iso(0),
        "planned_end": iso(5),
        "estimated_duration_days": 5,
        "planned_cost": "100",
    }
    payload.update(overrides)
    response = client.post(f"/phases/{phase_id}/tasks", json=payload)
    assert response.status_code == expect, response.get_json()
    return response.get_json() if expect == 201 else response


def add_dependency(client, successor_id, predecessor_id, dependency_type="FS", lag_days=0, expect=201):
    response = client.post(
        f"/tasks/{successor_id}/dependencies",
        json={
            "predecessor_task_id": predecessor_id,
            "dependency_type": dependency_type,
            "lag_days": lag_days,
        },
    )
    assert response.status_code == expect, response.get_json()
    return response.get_json() if expect == 201 else response


def add_member(client, project_id, user_id, role="contributor", expect=201):
    response = client.post(
        f"/projects/{project_id}/members",
        json={"user_id": user_id, "project_role": role},
    )
    assert response.status_code == expect, response.get_json()
    return response.get_json() if expect == 201 else response


def assign(client, task_id, user_id, allocation=100, expect=201):
    response = client.post(
        f"/tasks/{task_id}/assignments",
        json={"user_id": user_id, "allocation_percent": allocation},
    )
    assert response.status_code == expect, response.get_json()
    return response.get_json() if expect == 201 else response

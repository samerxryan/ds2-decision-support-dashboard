"""Cloisonnement des projets et permissions par rôle projet.

Chaque test vérifie que l'accès est refusé côté serveur (403) et non seulement
masqué dans l'interface.
"""
from support import add_member, create_phase, create_project, create_task


def test_anonymous_cannot_reach_api(anon):
    for path in ("/projects", "/dashboard", "/meta/enums", "/users"):
        response = anon.get(path)
        assert response.status_code == 401, path
        assert response.get_json()["error"]["code"] == "UNAUTHORIZED"


def test_outsider_cannot_read_project_or_its_children(chef, outsider):
    project = create_project(chef, "Projet confidentiel")
    phase = create_phase(chef, project["id"])
    task = create_task(chef, phase["id"])

    forbidden_paths = [
        f"/projects/{project['id']}",
        f"/projects/{project['id']}/phases",
        f"/projects/{project['id']}/tasks",
        f"/projects/{project['id']}/members",
        f"/projects/{project['id']}/activity",
        f"/projects/{project['id']}/dashboard",
        f"/projects/{project['id']}/costs",
        f"/projects/{project['id']}/quality-checks",
        f"/projects/{project['id']}/risks",
        f"/projects/{project['id']}/decisions",
        f"/projects/{project['id']}/schedule/gantt",
        f"/projects/{project['id']}/schedule/pert",
        f"/projects/{project['id']}/report-summary",
        f"/phases/{phase['id']}/tasks",
        f"/tasks/{task['id']}",
        f"/tasks/{task['id']}/dependencies",
        f"/tasks/{task['id']}/assignments",
    ]
    for path in forbidden_paths:
        response = outsider.get(path)
        assert response.status_code == 403, path
        assert response.get_json()["error"]["code"] == "FORBIDDEN"


def test_outsider_cannot_mutate_foreign_project(chef, outsider):
    project = create_project(chef, "Projet verrouillé")
    phase = create_phase(chef, project["id"])
    task = create_task(chef, phase["id"])
    chef_id = chef.me().get_json()["user"]["id"]

    mutations = [
        ("patch", f"/projects/{project['id']}", {"name": "Piraté"}),
        ("delete", f"/projects/{project['id']}", None),
        ("post", f"/projects/{project['id']}/phases", {"name": "Phase pirate"}),
        ("patch", f"/phases/{phase['id']}", {"name": "Phase piratée"}),
        ("post", f"/phases/{phase['id']}/tasks", {"title": "Tâche pirate"}),
        ("patch", f"/tasks/{task['id']}", {"title": "Tâche piratée"}),
        ("delete", f"/tasks/{task['id']}", None),
        ("post", f"/tasks/{task['id']}/dependencies", {"predecessor_task_id": str(task["id"])}),
        ("post", f"/tasks/{task['id']}/assignments", {"user_id": chef_id}),
        ("post", f"/projects/{project['id']}/costs", {"label": "X", "amount": "1", "entry_date": "2026-01-01"}),
        ("post", f"/projects/{project['id']}/quality-checks", {"title": "X"}),
        ("post", f"/projects/{project['id']}/risks", {"title": "X"}),
        ("post", f"/projects/{project['id']}/decisions", {"title": "X", "decision_text": "Y"}),
    ]
    for method, path, payload in mutations:
        response = outsider.request(method.upper(), path, json=payload)
        assert response.status_code == 403, (method, path)


def test_administrator_sees_any_project(admin, chef):
    project = create_project(chef, "Projet du chef")
    response = admin.get(f"/projects/{project['id']}")
    assert response.status_code == 200
    body = response.get_json()
    assert body["permissions"]["can_manage"] is True
    assert body["permissions"]["role"] == "admin"
    assert admin.get(f"/projects/{project['id']}/dashboard").status_code == 200


def test_project_viewer_is_read_only(chef, membre, baseline):
    project = create_project(chef, "Projet observé")
    add_member(chef, project["id"], baseline["membre"]["id"], "viewer")

    assert membre.get(f"/projects/{project['id']}").status_code == 200
    detail = membre.get(f"/projects/{project['id']}").get_json()
    assert detail["permissions"]["role"] == "viewer"
    assert detail["permissions"]["can_manage"] is False
    assert detail["permissions"]["can_contribute"] is False

    for path, payload in (
        (f"/projects/{project['id']}/phases", {"name": "Phase"}),
        (f"/projects/{project['id']}/costs", {"label": "X", "amount": "1", "entry_date": "2026-01-01"}),
        (f"/projects/{project['id']}/quality-checks", {"title": "X"}),
        (f"/projects/{project['id']}/risks", {"title": "X"}),
    ):
        assert membre.post(path, json=payload).status_code == 403, path


def test_contributor_cannot_manage_planning(chef, membre, baseline):
    project = create_project(chef, "Projet contributif")
    phase = create_phase(chef, project["id"])
    task = create_task(chef, phase["id"])
    add_member(chef, project["id"], baseline["membre"]["id"], "contributor")

    assert membre.get(f"/projects/{project['id']}").status_code == 200
    assert membre.post(f"/projects/{project['id']}/phases", json={"name": "Phase"}).status_code == 403
    assert membre.post(f"/phases/{phase['id']}/tasks", json={"title": "Tâche"}).status_code == 403
    assert membre.patch(f"/tasks/{task['id']}", json={"title": "Renommée"}).status_code == 403
    assert membre.delete(f"/tasks/{task['id']}").status_code == 403
    assert membre.post(f"/projects/{project['id']}/costs", json={"label": "X", "amount": "1", "entry_date": "2026-01-01"}).status_code == 403

    # La contribution reste possible : contrôles qualité, risques, avancement affecté.
    assert membre.post(f"/projects/{project['id']}/quality-checks", json={"title": "Recette"}).status_code == 201
    assert membre.post(f"/projects/{project['id']}/risks", json={"title": "Risque"}).status_code == 201
    assert membre.patch(f"/tasks/{task['id']}/progress", json={"progress": 25}).status_code == 403


def test_assigned_contributor_can_update_progress(chef, membre, baseline):
    project = create_project(chef, "Projet affecté")
    phase = create_phase(chef, project["id"])
    task = create_task(chef, phase["id"])
    add_member(chef, project["id"], baseline["membre"]["id"], "contributor")
    chef.post(f"/tasks/{task['id']}/assignments", json={"user_id": baseline["membre"]["id"]})

    response = membre.patch(f"/tasks/{task['id']}/progress", json={"progress": 60, "status": "in_progress"})
    assert response.status_code == 200
    assert response.get_json()["progress"] == 60.0
    assert response.get_json()["status"] == "in_progress"


def test_another_contributor_cannot_update_unassigned_task(chef, membre, outsider, baseline):
    project = create_project(chef, "Projet segmenté")
    phase = create_phase(chef, project["id"])
    task = create_task(chef, phase["id"])
    add_member(chef, project["id"], baseline["membre"]["id"], "contributor")
    add_member(chef, project["id"], baseline["outsider"]["id"], "contributor")
    chef.post(f"/tasks/{task['id']}/assignments", json={"user_id": baseline["membre"]["id"]})

    response = outsider.patch(f"/tasks/{task['id']}/progress", json={"progress": 10})
    assert response.status_code == 403


def test_dashboard_only_lists_accessible_projects(chef, outsider, admin):
    create_project(chef, "Projet privé")
    assert outsider.get("/dashboard").get_json()["summary"]["project_count"] == 0
    assert chef.get("/dashboard").get_json()["summary"]["project_count"] == 1
    assert admin.get("/dashboard").get_json()["summary"]["project_count"] == 1

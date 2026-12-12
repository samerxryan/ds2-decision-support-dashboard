"""CRUD projets, archivage et gestion des membres."""
from support import add_member, create_project, iso


def test_create_project_sets_owner_and_membership(chef):
    project = create_project(chef, "Projet Alpha")
    assert project["name"] == "Projet Alpha"
    assert project["owner"]["email"] == "chef@test.local"
    assert project["phase_count"] == 0
    assert project["member_count"] == 1

    detail = chef.get(f"/projects/{project['id']}").get_json()
    assert detail["permissions"]["can_manage"] is True
    assert detail["permissions"]["role"] == "manager"
    assert any(member["project_role"] == "manager" and member["user"]["email"] == "chef@test.local" for member in detail["members"])


def test_project_creation_requires_manager_role(membre):
    response = create_project(membre, "Interdit", expect=403)
    assert response.get_json()["error"]["code"] == "FORBIDDEN"


def test_project_dates_are_validated(chef):
    response = create_project(chef, "Dates invalides", start_date=iso(10), end_date=iso(2), expect=422)
    assert "end_date" in response.get_json()["error"]["details"]


def test_project_name_is_required(chef):
    response = create_project(chef, "", expect=422)
    assert "name" in response.get_json()["error"]["details"]


def test_project_update_is_partial(chef):
    project = create_project(chef, "Avant", description="Description initiale")
    response = chef.patch(f"/projects/{project['id']}", json={"name": "Après"})
    assert response.status_code == 200
    assert response.get_json()["name"] == "Après"
    assert response.get_json()["description"] == "Description initiale"


def test_project_update_forbidden_for_non_manager(membre, chef):
    project = create_project(chef)
    response = membre.patch(f"/projects/{project['id']}", json={"name": "Pirate"})
    assert response.status_code == 403


def test_archive_hides_project_unless_requested(chef):
    project = create_project(chef, "À archiver")
    assert chef.delete(f"/projects/{project['id']}").status_code == 200

    visible = chef.get("/projects").get_json()
    assert all(item["id"] != project["id"] for item in visible["data"])

    archived = chef.get("/projects?include_archived=true").get_json()
    archived_project = next(item for item in archived["data"] if item["id"] == project["id"])
    assert archived_project["status"] == "archived"
    assert archived_project["archived_at"]


def test_project_can_be_unarchived(chef):
    project = create_project(chef, "Réversible")
    chef.delete(f"/projects/{project['id']}")
    response = chef.patch(f"/projects/{project['id']}", json={"archived": False})
    assert response.status_code == 200
    assert response.get_json()["archived_at"] is None
    assert response.get_json()["status"] == "planned"


def test_list_projects_supports_search_and_status(chef):
    create_project(chef, "Refonte portail", status="in_progress")
    create_project(chef, "Application mobile", status="planned")
    found = chef.get("/projects?q=portail").get_json()["data"]
    assert len(found) == 1 and found[0]["name"] == "Refonte portail"
    planned = chef.get("/projects?status=planned").get_json()["data"]
    assert len(planned) == 1 and planned[0]["name"] == "Application mobile"


def test_add_update_and_remove_member(chef, membre, baseline):
    project = create_project(chef, "Projet équipe")
    member = add_member(chef, project["id"], baseline["membre"]["id"], "contributor")
    assert member["project_role"] == "contributor"
    assert member["user"]["email"] == "membre@test.local"

    listing = chef.get(f"/projects/{project['id']}/members").get_json()["data"]
    assert len(listing) == 2

    response = chef.patch(
        f"/projects/{project['id']}/members/{member['id']}",
        json={"project_role": "viewer"},
    )
    assert response.status_code == 200
    assert response.get_json()["project_role"] == "viewer"

    assert chef.delete(f"/projects/{project['id']}/members/{member['id']}").status_code == 204
    assert len(chef.get(f"/projects/{project['id']}/members").get_json()["data"]) == 1


def test_duplicate_member_is_rejected(chef, baseline):
    project = create_project(chef, "Projet doublon")
    add_member(chef, project["id"], baseline["membre"]["id"])
    response = add_member(chef, project["id"], baseline["membre"]["id"], expect=409)
    assert response.get_json()["error"]["code"] == "CONFLICT"


def test_inactive_member_cannot_be_added(admin, chef, baseline):
    project = create_project(chef, "Projet inactif")
    admin.patch(f"/users/{baseline['membre']['id']}/status", json={"is_active": False})
    response = add_member(chef, project["id"], baseline["membre"]["id"], expect=422)
    assert response.get_json()["error"]["code"] == "INACTIVE_USER"


def test_owner_cannot_be_removed_or_reroled(chef, baseline):
    project = create_project(chef, "Projet propriétaire")
    owner_member = chef.get(f"/projects/{project['id']}/members").get_json()["data"][0]
    assert chef.delete(f"/projects/{project['id']}/members/{owner_member['id']}").status_code == 409
    response = chef.patch(
        f"/projects/{project['id']}/members/{owner_member['id']}",
        json={"project_role": "viewer"},
    )
    assert response.status_code == 409


def test_project_of_other_user_is_not_listed(chef, outsider):
    create_project(chef, "Projet privé")
    assert outsider.get("/projects").get_json()["data"] == []


def test_add_member_unknown_user_returns_404(chef):
    project = create_project(chef, "Projet inconnu")
    response = add_member(chef, project["id"], "11111111-1111-1111-1111-111111111111", expect=404)
    assert response.get_json()["error"]["code"] == "NOT_FOUND"

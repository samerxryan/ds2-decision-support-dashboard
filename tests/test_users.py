"""Gestion des comptes et rôles globaux."""
from conftest import BASELINE, PASSWORD


def _new_user_payload(email="test.nouveau@example.test", **overrides):
    payload = {
        "full_name": "Nouveau Compte",
        "email": email,
        "password": "MotDePasse123!",
        "job_title": "Analyste",
        "roles": ["team_member"],
    }
    payload.update(overrides)
    return payload


def test_user_list_requires_admin_or_manager(admin, chef, membre):
    assert admin.get("/users").status_code == 200
    assert chef.get("/users").status_code == 200
    response = membre.get("/users")
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "FORBIDDEN"


def test_user_list_supports_search_and_pagination(admin):
    body = admin.get("/users?q=Chef&per_page=1").get_json()
    assert body["meta"]["per_page"] == 1
    assert all("chef" in user["email"] or "Chef" in user["full_name"] for user in body["data"])

    page_two = admin.get("/users?per_page=2&page=2").get_json()
    assert page_two["meta"]["page"] == 2
    assert page_two["meta"]["total"] >= len(BASELINE)


def test_admin_creates_user_who_can_login(admin, make_client):
    response = admin.post("/users", json=_new_user_payload())
    assert response.status_code == 201, response.get_json()
    created = response.get_json()
    assert created["email"] == "test.nouveau@example.test"
    assert created["roles"] == ["team_member"]
    assert created["is_active"] is True
    assert "password_hash" not in created

    client = make_client()
    login = client.login("test.nouveau@example.test", "MotDePasse123!")
    assert login.status_code == 200
    assert login.get_json()["user"]["full_name"] == "Nouveau Compte"


def test_duplicate_email_and_weak_password_are_rejected(admin):
    assert admin.post("/users", json=_new_user_payload()).status_code == 201

    duplicate = admin.post("/users", json=_new_user_payload(full_name="Doublon"))
    assert duplicate.status_code == 409
    assert duplicate.get_json()["error"]["code"] == "CONFLICT"

    weak = admin.post("/users", json=_new_user_payload("test.faible@example.test", password="court"))
    assert weak.status_code == 422
    assert "password" in weak.get_json()["error"]["details"]

    unknown_role = admin.post("/users", json=_new_user_payload("test.role@example.test", roles=["super_admin"]))
    assert unknown_role.status_code == 422
    assert "roles" in unknown_role.get_json()["error"]["details"]

    no_role = admin.post("/users", json=_new_user_payload("test.sansrole@example.test", roles=[]))
    assert no_role.status_code == 422


def test_only_admin_can_manage_accounts(chef, membre, baseline):
    payload = _new_user_payload("test.interdit@example.test")
    assert chef.post("/users", json=payload).status_code == 403
    assert membre.post("/users", json=payload).status_code == 403
    assert chef.patch(f"/users/{baseline['membre']['id']}", json={"job_title": "X"}).status_code == 403
    assert chef.patch(f"/users/{baseline['membre']['id']}/status", json={"is_active": False}).status_code == 403


def test_user_can_read_own_profile_only(chef, membre, baseline):
    own = chef.get(f"/users/{baseline['chef']['id']}")
    assert own.status_code == 200
    assert own.get_json()["email"] == "chef@test.local"

    other = chef.get(f"/users/{baseline['membre']['id']}")
    assert other.status_code == 403

    assert membre.get(f"/users/{baseline['membre']['id']}").status_code == 200


def test_admin_updates_profile_and_roles(admin, baseline):
    user_id = baseline["membre"]["id"]
    response = admin.patch(
        f"/users/{user_id}",
        json={"full_name": "Membre Renommé", "job_title": "Développeur", "roles": ["team_member", "viewer"]},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["full_name"] == "Membre Renommé"
    assert body["job_title"] == "Développeur"
    assert set(body["roles"]) == {"team_member", "viewer"}

    conflict = admin.patch(f"/users/{user_id}", json={"email": "chef@test.local"})
    assert conflict.status_code == 422
    assert "email" in conflict.get_json()["error"]["details"]

    invalid = admin.patch(f"/users/{user_id}", json={"email": "sans-arobase"})
    assert invalid.status_code == 422


def test_account_status_toggles_and_self_protection(admin, membre, baseline):
    admin_id = admin.me().get_json()["user"]["id"]
    response = admin.patch(f"/users/{admin_id}/status", json={"is_active": False})
    assert response.status_code == 403
    assert "propre compte" in response.get_json()["error"]["message"]

    user_id = baseline["membre"]["id"]
    deactivated = admin.patch(f"/users/{user_id}/status", json={"is_active": False})
    assert deactivated.status_code == 200
    assert deactivated.get_json()["is_active"] is False

    reactivated = admin.patch(f"/users/{user_id}/status", json={"is_active": True})
    assert reactivated.status_code == 200
    assert reactivated.get_json()["is_active"] is True


def test_deactivated_user_session_is_invalidated(admin, make_client, baseline):
    client = make_client(BASELINE["membre"][1])
    assert client.me().status_code == 200
    admin.patch(f"/users/{baseline['membre']['id']}/status", json={"is_active": False})
    assert client.me().status_code == 401


def test_roles_catalog_is_exposed(admin):
    body = admin.get("/roles").get_json()
    names = {role["name"] for role in body["data"]}
    assert names == {"admin", "project_manager", "team_member", "viewer"}

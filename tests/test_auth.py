"""Authentification, session et protection CSRF."""
from conftest import BASELINE, PASSWORD


def test_login_returns_user_and_new_csrf_token(make_client):
    client = make_client()
    response = client.login("chef@test.local", PASSWORD)
    assert response.status_code == 200
    body = response.get_json()
    assert body["user"]["email"] == "chef@test.local"
    assert "project_manager" in body["user"]["roles"]
    assert body["csrf_token"] and body["csrf_token"] == client.csrf
    assert "password" not in body["user"]


def test_me_returns_session_user(admin):
    response = admin.me()
    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == BASELINE["admin"][1]
    assert response.get_json()["csrf_token"] == admin.csrf


def test_me_requires_authentication(anon):
    response = anon.me()
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHORIZED"


def test_login_rejects_wrong_password(make_client):
    client = make_client()
    response = client.login("chef@test.local", "MauvaisMotDePasse!")
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_rejects_unknown_email(make_client):
    client = make_client()
    response = client.login("inconnu@test.local", PASSWORD)
    assert response.status_code == 401


def test_unsafe_request_without_csrf_is_rejected(anon):
    response = anon.client.post("/api/v1/auth/logout")
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "CSRF_ERROR"


def test_unsafe_request_with_invalid_csrf_is_rejected(anon):
    anon._refresh_csrf()
    response = anon.client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": "invalide"})
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "CSRF_ERROR"


def test_logout_clears_session(admin):
    assert admin.logout().status_code == 200
    assert admin.me().status_code == 401


def test_disabled_account_cannot_login(admin, make_client, baseline):
    user_id = baseline["membre"]["id"]
    assert admin.patch(f"/users/{user_id}/status", json={"is_active": False}).status_code == 200
    client = make_client()
    response = client.login(BASELINE["membre"][1], PASSWORD)
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "ACCOUNT_DISABLED"


def test_csrf_endpoint_is_idempotent(anon):
    first = anon.client.get("/api/v1/auth/csrf").get_json()["csrf_token"]
    second = anon.client.get("/api/v1/auth/csrf").get_json()["csrf_token"]
    assert first == second


def test_login_is_case_insensitive_on_email(make_client):
    client = make_client()
    response = client.login("CHEF@TEST.LOCAL", PASSWORD)
    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == "chef@test.local"

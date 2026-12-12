"""Configuration pytest : base PostgreSQL dédiée, migrations et jeu de base.

La suite s'exécute contre la base ``ds2_test`` définie par ``TEST_DATABASE_URL``.
Le schéma est recréé par les migrations Alembic à chaque session, puis les
données de projet sont tronquées avant chaque test.
"""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from flask_migrate import upgrade  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app import create_app  # noqa: E402
from app.config import TestConfig  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Role, User  # noqa: E402
from app.utils.security import hash_password  # noqa: E402

PASSWORD = "Password123!"
BASELINE = {
    "admin": ("Admin Test", "admin@test.local", "admin@test.local", ["admin", "project_manager"]),
    "chef": ("Chef Test", "chef@test.local", "chef@test.local", ["project_manager"]),
    "membre": ("Membre Test", "membre@test.local", "membre@test.local", ["team_member"]),
    "outsider": ("Autre Test", "autre@test.local", "autre@test.local", ["team_member"]),
    "moa": ("MOA Test", "moa@test.local", "moa@test.local", ["viewer"]),
}

ROLE_DESCRIPTIONS = {
    "admin": "Administrateur",
    "project_manager": "Chef de projet",
    "team_member": "Membre d'équipe",
    "viewer": "Lecteur / MOA",
}


def _get_or_create_role(name):
    role = Role.query.filter_by(name=name).first()
    if role is None:
        role = Role(name=name, description=ROLE_DESCRIPTIONS[name])
        db.session.add(role)
        db.session.flush()
    return role


def _seed_baseline():
    for full_name, email, _password, roles in BASELINE.values():
        user = User.query.filter(db.func.lower(User.email) == email).first()
        if user is None:
            user = User(
                full_name=full_name,
                email=email,
                job_title="Compte de test",
                password_hash=hash_password(PASSWORD),
                is_active=True,
            )
            db.session.add(user)
        user.roles = [_get_or_create_role(name) for name in roles]
        user.is_active = True
    db.session.commit()


@pytest.fixture(scope="session")
def app():
    application = create_app(TestConfig)
    application.config.update({"SERVER_NAME": None, "PREFERRED_URL_SCHEME": "http"})
    with application.app_context():
        db.session.remove()
        db.engine.dispose()
        with db.engine.connect() as connection:
            connection.execute(text("DROP SCHEMA public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
            connection.commit()
        upgrade(directory=str(BACKEND / "migrations"))
        _seed_baseline()
    yield application
    with application.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture(autouse=True)
def clean_state(app):
    """Isole chaque test : aucun projet, journal ni compte de test résiduel."""
    with app.app_context():
        db.session.execute(text("TRUNCATE TABLE projects, audit_logs CASCADE"))
        db.session.execute(text("DELETE FROM users WHERE email LIKE 'test.%@example.test'"))
        db.session.execute(text("UPDATE users SET is_active = true WHERE email LIKE '%@test.local'"))
        db.session.commit()
    yield


@pytest.fixture(scope="session")
def baseline(app):
    with app.app_context():
        users = {key: User.query.filter_by(email=value[1]).first() for key, value in BASELINE.items()}
        return {key: {"id": str(user.id), "email": user.email, "full_name": user.full_name, "roles": user.role_names()} for key, user in users.items()}


class ApiClient:
    """Client HTTP de test avec session, en-tête CSRF et helpers JSON."""

    def __init__(self, app, email=None, password=PASSWORD):
        self.app = app
        self.client = app.test_client()
        self.csrf = None
        if email:
            self.login(email, password)

    def _refresh_csrf(self):
        response = self.client.get("/api/v1/auth/csrf")
        assert response.status_code == 200
        self.csrf = response.get_json()["csrf_token"]

    def login(self, email, password=PASSWORD):
        self._refresh_csrf()
        response = self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
            headers={"X-CSRF-Token": self.csrf},
        )
        if response.status_code == 200:
            self.csrf = response.get_json()["csrf_token"]
        return response

    def me(self):
        return self.client.get("/api/v1/auth/me")

    def logout(self):
        return self.request("POST", "/auth/logout")

    def request(self, method, path, json=None, headers=None, **kwargs):
        final_headers = dict(headers or {})
        if method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
            if self.csrf is None:
                self._refresh_csrf()
            final_headers.setdefault("X-CSRF-Token", self.csrf)
        return self.client.open(f"/api/v1{path}", method=method, json=json, headers=final_headers, **kwargs)

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path, json=None, **kwargs):
        return self.request("POST", path, json=json, **kwargs)

    def patch(self, path, json=None, **kwargs):
        return self.request("PATCH", path, json=json, **kwargs)

    def delete(self, path, **kwargs):
        return self.request("DELETE", path, **kwargs)


@pytest.fixture
def make_client(app):
    def factory(email=None, password=PASSWORD):
        return ApiClient(app, email, password)

    return factory


@pytest.fixture
def admin(make_client):
    return make_client(BASELINE["admin"][1])


@pytest.fixture
def chef(make_client):
    return make_client(BASELINE["chef"][1])


@pytest.fixture
def membre(make_client):
    return make_client(BASELINE["membre"][1])


@pytest.fixture
def outsider(make_client):
    return make_client(BASELINE["outsider"][1])


@pytest.fixture
def moa(make_client):
    return make_client(BASELINE["moa"][1])


@pytest.fixture
def anon(make_client):
    return make_client()

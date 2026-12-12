"""Migrations Alembic et intégrité du schéma PostgreSQL."""
from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from app.extensions import db

BACKEND = Path(__file__).resolve().parents[1] / "backend"
MIGRATIONS = BACKEND / "migrations"

EXPECTED_TABLES = {
    "roles",
    "users",
    "user_roles",
    "projects",
    "project_members",
    "phases",
    "tasks",
    "task_dependencies",
    "task_assignments",
    "cost_entries",
    "quality_checks",
    "risks",
    "decisions",
    "audit_logs",
    "alembic_version",
}


def _script_directory():
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    return ScriptDirectory.from_config(config)


def test_database_is_at_alembic_head(app):
    with app.app_context():
        with db.engine.connect() as connection:
            current = MigrationContext.configure(connection).get_current_revision()
        head = _script_directory().get_current_head()
        assert head == "07e3a106a4ea"
        assert current == head


def test_single_migration_head(app):
    script = _script_directory()
    heads = script.get_heads()
    assert len(heads) == 1
    revisions = list(script.walk_revisions())
    assert revisions[-1].revision == "07e3a106a4ea"
    assert revisions[-1].down_revision is None


def test_expected_tables_and_constraints_exist(app):
    with app.app_context():
        inspector = inspect(db.engine)
        tables = set(inspector.get_table_names())
        assert EXPECTED_TABLES <= tables

        user_indexes = {index["name"]: index for index in inspector.get_indexes("users")}
        email_index = next(
            index for name, index in user_indexes.items() if index["column_names"] == ["email"]
        )
        assert email_index["unique"] is True

        dependency_uniques = {constraint["name"] for constraint in inspector.get_unique_constraints("task_dependencies")}
        assert "uq_dependency_pair" in dependency_uniques

        phase_uniques = {constraint["name"] for constraint in inspector.get_unique_constraints("phases")}
        assert "uq_phase_sequence" in phase_uniques

        task_checks = {constraint["name"] for constraint in inspector.get_check_constraints("tasks")}
        assert {"ck_tasks_progress_range", "ck_tasks_duration_positive"} <= task_checks

        project_checks = {constraint["name"] for constraint in inspector.get_check_constraints("projects")}
        assert "ck_projects_dates_order" in project_checks


def test_foreign_keys_enforce_cascades(app):
    with app.app_context():
        inspector = inspect(db.engine)
        for table, target in (
            ("phases", "projects"),
            ("tasks", "phases"),
            ("project_members", "projects"),
            ("cost_entries", "projects"),
        ):
            foreign_keys = inspector.get_foreign_keys(table)
            match = next(fk for fk in foreign_keys if fk["referred_table"] == target)
            assert match["options"].get("ondelete", "").upper() == "CASCADE"

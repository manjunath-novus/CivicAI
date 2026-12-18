"""Automated Alembic migration tests for CivicAI."""

import os
import subprocess
import sys

from pathlib import Path

import pytest

from sqlalchemy import (
    create_engine,
    inspect,
    text
)


# ==========================================
# MIGRATION CONFIGURATION
# ==========================================


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PRE_COMPLAINT_REVISION = "2b513f39081e"

EXPECTED_TABLES = {

    "alembic_version",

    "departments",

    "users",

    "complaints",

    "complaint_status_history"
}


# ==========================================
# ALEMBIC COMMAND HELPER
# ==========================================


def run_alembic(database_url, *arguments):

    """Run Alembic against an isolated test database."""

    environment = os.environ.copy()

    environment["DATABASE_URL"] = database_url

    # Test-only secret for application configuration.

    environment["JWT_SECRET_KEY"] = (
        "civicai-migration-test-secret-not-for-production"
    )

    result = subprocess.run(

        [
            sys.executable,

            "-m",

            "alembic",

            *arguments
        ],

        cwd=PROJECT_ROOT,

        env=environment,

        capture_output=True,

        text=True,

        timeout=60
    )

    assert result.returncode == 0, (

        f"Alembic command failed: {arguments}\n"

        f"STDOUT:\n{result.stdout}\n"

        f"STDERR:\n{result.stderr}"
    )

    return result.stdout + result.stderr


# ==========================================
# ISOLATED DATABASE FIXTURE
# ==========================================


@pytest.fixture
def migration_database_url(tmp_path):

    """Create a unique database URL for each test."""

    database_file = (
        tmp_path / "civicai_migration_test.db"
    )

    return f"sqlite:///{database_file.as_posix()}"


# ==========================================
# DATABASE INSPECTION HELPERS
# ==========================================


def get_table_names(database_url):

    engine = create_engine(database_url)

    try:

        return set(
            inspect(engine).get_table_names()
        )

    finally:

        engine.dispose()


def read_existing_records(database_url):

    """Read existing users and departments."""

    engine = create_engine(database_url)

    try:

        with engine.connect() as connection:

            users = connection.execute(

                text(
                    "SELECT * FROM users ORDER BY id"
                )

            ).all()

            departments = connection.execute(

                text(
                    "SELECT * FROM departments ORDER BY id"
                )

            ).all()

            return users, departments

    finally:

        engine.dispose()


# ==========================================
# MIGRATION TESTS
# ==========================================


# Test 1

def test_migration_fresh_database_upgrade(
    migration_database_url
):

    """Verify the complete migration chain from scratch."""

    run_alembic(

        migration_database_url,

        "upgrade",

        "head"
    )

    tables = get_table_names(
        migration_database_url
    )

    assert EXPECTED_TABLES.issubset(tables)


# Test 2

def test_migration_preserves_existing_records(
    migration_database_url
):

    """Verify that upgrading preserves existing records."""

    run_alembic(

        migration_database_url,

        "upgrade",

        PRE_COMPLAINT_REVISION
    )

    engine = create_engine(
        migration_database_url
    )

    try:

        with engine.begin() as connection:

            connection.execute(

                text(
                    """
                    INSERT INTO users (
                        name,
                        email,
                        phone,
                        password_hash,
                        role,
                        is_active,
                        department_id,
                        created_at
                    )
                    VALUES (
                        :name,
                        :email,
                        :phone,
                        :password_hash,
                        :role,
                        :is_active,
                        NULL,
                        :created_at
                    )
                    """
                ),

                {

                    "name": "Migration Test Citizen",

                    "email": "migration@example.com",

                    "phone": "9876520001",

                    "password_hash":
                        "test-only-placeholder-not-a-real-hash",

                    "role": "citizen",

                    "is_active": True,

                    "created_at":
                        "2026-12-14 10:30:00"
                }
            )

    finally:

        engine.dispose()

    before = read_existing_records(
        migration_database_url
    )

    assert len(before[0]) >= 1

    assert len(before[1]) == 8

    run_alembic(

        migration_database_url,

        "upgrade",

        "head"
    )

    after = read_existing_records(
        migration_database_url
    )

    # Every existing user and department row
    # must remain unchanged.

    assert before == after

    assert EXPECTED_TABLES.issubset(

        get_table_names(
            migration_database_url
        )
    )


# Test 3

def test_migration_constraints_and_indexes(
    migration_database_url
):

    """Verify physical database integrity constraints."""

    run_alembic(

        migration_database_url,

        "upgrade",

        "head"
    )

    engine = create_engine(
        migration_database_url
    )

    try:

        inspector = inspect(engine)

        complaint_constraints = {

            constraint["name"]

            for constraint in
            inspector.get_check_constraints(
                "complaints"
            )
        }

        history_constraints = {

            constraint["name"]

            for constraint in
            inspector.get_check_constraints(
                "complaint_status_history"
            )
        }

        assert {

            "ck_complaints_valid_category",

            "ck_complaints_valid_priority",

            "ck_complaints_valid_status",

            "ck_complaints_valid_latitude",

            "ck_complaints_valid_longitude",

            "ck_complaints_coordinate_pair",

            "ck_complaints_status_officer",

            "ck_complaints_pending_officer",

            "ck_complaints_resolution_timestamp"

        }.issubset(complaint_constraints)

        assert {

            "ck_history_valid_previous_status",

            "ck_history_valid_new_status",

            "ck_history_status_changed",

            "ck_history_initial_status"

        }.issubset(history_constraints)

        # Verify complaint foreign keys.

        complaint_foreign_keys = {

            (
                tuple(foreign_key["constrained_columns"]),

                foreign_key["referred_table"],

                tuple(foreign_key["referred_columns"])
            )

            for foreign_key in
            inspector.get_foreign_keys("complaints")
        }

        assert {

            (("citizen_id",), "users", ("id",)),

            (("officer_id",), "users", ("id",)),

            (("department_id",), "departments", ("id",))

        }.issubset(complaint_foreign_keys)

        # Verify history foreign keys.

        history_foreign_keys = {

            (
                tuple(foreign_key["constrained_columns"]),

                foreign_key["referred_table"],

                tuple(foreign_key["referred_columns"])
            )

            for foreign_key in
            inspector.get_foreign_keys(
                "complaint_status_history"
            )
        }

        assert {

            (
                ("complaint_id",),
                "complaints",
                ("id",)
            ),

            (
                ("changed_by_id",),
                "users",
                ("id",)
            )

        }.issubset(history_foreign_keys)

        # Verify unique complaint reference.

        unique_indexes = {

            tuple(index["column_names"])

            for index in inspector.get_indexes(
                "complaints"
            )

            if index["unique"]
        }

        unique_constraints = {

            tuple(constraint["column_names"])

            for constraint in
            inspector.get_unique_constraints(
                "complaints"
            )
        }

        assert ("reference_id",) in (

            unique_indexes | unique_constraints
        )

        # Verify frequently queried column indexes.

        complaint_indexes = {

            tuple(index["column_names"])

            for index in inspector.get_indexes(
                "complaints"
            )
        }

        assert {

            ("citizen_id",),

            ("department_id",),

            ("officer_id",),

            ("category",),

            ("priority",),

            ("status",),

            ("created_at",)

        }.issubset(complaint_indexes)

        history_indexes = {

            tuple(index["column_names"])

            for index in inspector.get_indexes(
                "complaint_status_history"
            )
        }

        assert {

            ("complaint_id",),

            ("changed_by_id",),

            ("created_at",)

        }.issubset(history_indexes)

    finally:

        engine.dispose()


# Test 4

def test_migration_downgrade_and_reupgrade(
    migration_database_url
):

    """Verify reversible schema changes in a test database."""

    run_alembic(

        migration_database_url,

        "upgrade",

        "head"
    )

    existing_records = read_existing_records(
        migration_database_url
    )

    run_alembic(

        migration_database_url,

        "downgrade",

        PRE_COMPLAINT_REVISION
    )

    tables = get_table_names(
        migration_database_url
    )

    assert "complaints" not in tables

    assert "complaint_status_history" not in tables

    assert "users" in tables

    assert "departments" in tables

    assert read_existing_records(

        migration_database_url

    ) == existing_records

    # Reapply the complaint migration.

    run_alembic(

        migration_database_url,

        "upgrade",

        "head"
    )

    assert EXPECTED_TABLES.issubset(

        get_table_names(
            migration_database_url
        )
    )

    assert read_existing_records(

        migration_database_url

    ) == existing_records


# Test 5

def test_migration_matches_orm_metadata(
    migration_database_url
):

    """Verify Alembic detects no outstanding schema changes."""

    run_alembic(

        migration_database_url,

        "upgrade",

        "head"
    )

    output = run_alembic(

        migration_database_url,

        "check"
    )

    assert "No new upgrade operations detected" in output

def test_version_migration_preserves_existing_complaint(migration_database_url):
    """An existing row receives version 1 without losing complaint data."""
    previous_revision = "0e696332c0d6"
    run_alembic(migration_database_url, "upgrade", previous_revision)

    engine = create_engine(migration_database_url)
    try:
        with engine.begin() as connection:
            connection.execute(text("""
                INSERT INTO users
                    (name, email, phone, password_hash, role, is_active, created_at)
                VALUES
                    ('Existing Citizen', 'version@example.com', '9876541234',
                     'test-only-placeholder', 'citizen', 1, '2026-12-14 10:30:00')
            """))
            connection.execute(text("""
                INSERT INTO complaints
                    (reference_id, citizen_id, department_id, title,
                     description, category, priority, status, address,
                     created_at, updated_at)
                VALUES
                    ('CIV-VERSION-TEST',
                     (SELECT id FROM users WHERE email = 'version@example.com'),
                     (SELECT MIN(id) FROM departments),
                     'Existing pothole', 'Preserve this report', 'pothole',
                     'medium', 'pending', 'Fictional Street',
                     '2026-12-14 10:30:00', '2026-12-14 10:30:00')
            """))

        run_alembic(migration_database_url, "upgrade", "head")

        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT title, status, version_id FROM complaints
                WHERE reference_id = 'CIV-VERSION-TEST'
            """)).one()
            assert tuple(result) == ("Existing pothole", "pending", 1)

        properties = {
            column["name"]: column
            for column in inspect(engine).get_columns("complaints")
        }
        assert not properties["version_id"]["nullable"]

        run_alembic(migration_database_url, "downgrade", previous_revision)
        assert "version_id" not in {
            column["name"] for column in inspect(engine).get_columns("complaints")
        }
        with engine.connect() as connection:
            result = connection.execute(text("""
                SELECT title, status FROM complaints
                WHERE reference_id = 'CIV-VERSION-TEST'
            """)).one()
            assert tuple(result) == ("Existing pothole", "pending")

        run_alembic(migration_database_url, "upgrade", "head")
        with engine.connect() as connection:
            assert connection.scalar(text("""
                SELECT version_id FROM complaints
                WHERE reference_id = 'CIV-VERSION-TEST'
            """)) == 1
    finally:
        engine.dispose()

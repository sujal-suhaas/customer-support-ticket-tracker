from __future__ import annotations

from collections import Counter

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import TicketHistory, User
from tests.data_helpers import create_temp_database, open_database, run_alembic, schema_names


def _insert_user(connection, name: str, email: str, role: str) -> None:
    connection.exec_driver_sql(
        "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
        (name, email, "hash", role, "2026-12-01 10:00:00.000000"),
    )


def _insert_ticket(connection, *, status: str = "Open", priority: str = "Low", category: str = "Billing") -> None:
    connection.exec_driver_sql(
        """
        INSERT INTO tickets (
            title, description, customer_id, assignee_id, created_by_id,
            priority, status, category, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "Test ticket",
            "Test description",
            2,
            1,
            1,
            priority,
            status,
            category,
            "2026-12-01 10:00:00.000000",
            "2026-12-01 10:00:00.000000",
        ),
    )


def _prepare_users(database) -> None:
    with database.engine.begin() as connection:
        _insert_user(connection, "Agent", "agent@example.com", "agent")
        _insert_user(connection, "Customer", "customer@example.com", "customer")


def test_migration_creates_tables_indexes_and_triggers(tmp_path) -> None:
    database = create_temp_database(tmp_path)

    assert {
        "users",
        "tickets",
        "ticket_notes",
        "ticket_history",
        "alembic_version",
    }.issubset(schema_names(database.url, "table"))
    assert {
        "ix_users_email",
        "ix_tickets_status",
        "ix_tickets_priority",
        "ix_tickets_category",
        "ix_tickets_assignee_id",
        "ix_tickets_customer_id",
        "ix_tickets_created_at_id",
        "ix_ticket_notes_ticket_created_at",
        "ix_ticket_history_ticket_changed_at",
    }.issubset(schema_names(database.url, "index"))
    assert {"ticket_history_no_update", "ticket_history_no_delete"}.issubset(
        schema_names(database.url, "trigger")
    )


def test_migration_downgrade_and_reupgrade(tmp_path) -> None:
    database = create_temp_database(tmp_path)

    run_alembic("downgrade base", database.url, database.data_dir)
    assert not {"users", "tickets", "ticket_notes", "ticket_history"}.intersection(
        schema_names(database.url, "table")
    )

    run_alembic("upgrade head", database.url, database.data_dir)
    assert {"users", "tickets", "ticket_notes", "ticket_history"}.issubset(
        schema_names(database.url, "table")
    )
    assert {"ticket_history_no_update", "ticket_history_no_delete"}.issubset(
        schema_names(database.url, "trigger")
    )


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("role", "admin"),
        ("priority", "Critical"),
        ("status", "Pending"),
        ("category", "Sales"),
    ],
)
def test_enum_checks_reject_invalid_values(tmp_path, column, value) -> None:
    database = create_temp_database(tmp_path)
    _prepare_users(database)

    with pytest.raises(IntegrityError):
        with database.engine.begin() as connection:
            if column == "role":
                _insert_user(connection, "Invalid", "invalid@example.com", value)
            else:
                _insert_ticket(connection, **{column: value})


def test_foreign_keys_and_timestamp_check_are_enforced(tmp_path) -> None:
    database = create_temp_database(tmp_path)
    _prepare_users(database)

    with pytest.raises(IntegrityError):
        with database.engine.begin() as connection:
            connection.exec_driver_sql(
                """
                INSERT INTO tickets (
                    title, description, customer_id, assignee_id, created_by_id,
                    priority, status, category, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Bad customer",
                    "Description",
                    999,
                    None,
                    1,
                    "Low",
                    "Open",
                    "Billing",
                    "2026-12-01 10:00:00.000000",
                    "2026-12-01 10:00:00.000000",
                ),
            )

    with pytest.raises(IntegrityError):
        with database.engine.begin() as connection:
            connection.exec_driver_sql(
                """
                INSERT INTO tickets (
                    title, description, customer_id, assignee_id, created_by_id,
                    priority, status, category, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Bad timestamp",
                    "Description",
                    2,
                    None,
                    1,
                    "Low",
                    "Open",
                    "Billing",
                    "2026-12-02 10:00:00.000000",
                    "2026-12-01 10:00:00.000000",
                ),
            )


def test_email_unique_index_and_history_field_check(tmp_path) -> None:
    database = create_temp_database(tmp_path)
    _prepare_users(database)

    with pytest.raises(IntegrityError):
        with database.engine.begin() as connection:
            _insert_user(connection, "Duplicate", "agent@example.com", "agent")

    with database.engine.begin() as connection:
        _insert_ticket(connection)

    with pytest.raises(IntegrityError):
        with database.engine.begin() as connection:
            connection.exec_driver_sql(
                """
                INSERT INTO ticket_history (
                    ticket_id, changed_by_id, field, old_value, new_value, changed_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (1, 1, "title", "Old", "New", "2026-12-01 11:00:00.000000"),
            )


def test_history_triggers_block_update_and_delete(tmp_path) -> None:
    database = create_temp_database(tmp_path)
    _prepare_users(database)
    with database.engine.begin() as connection:
        _insert_ticket(connection)
        connection.exec_driver_sql(
            """
            INSERT INTO ticket_history (
                ticket_id, changed_by_id, field, old_value, new_value, changed_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (1, 1, "status", "Open", "In Progress", "2026-12-01 11:00:00.000000"),
        )

    with pytest.raises(IntegrityError):
        with database.engine.begin() as connection:
            connection.exec_driver_sql(
                "UPDATE ticket_history SET new_value = 'Resolved' WHERE id = 1"
            )

    with pytest.raises(IntegrityError):
        with database.engine.begin() as connection:
            connection.exec_driver_sql("DELETE FROM ticket_history WHERE id = 1")

    with database.session_factory() as session:
        assert session.scalar(select(func.count()).select_from(TicketHistory)) == 1
        assert session.scalar(select(TicketHistory.new_value)) == "In Progress"


def test_seed_guard_skips_when_any_user_exists(tmp_path) -> None:
    database = create_temp_database(tmp_path)
    with database.session_factory() as session:
        session.add(
            User(
                name="Existing",
                email="existing@example.com",
                password_hash="hash",
                role="agent",
            )
        )
        session.commit()

    from app.services.seed import SeedService

    with database.session_factory() as session:
        assert SeedService(session).seed_if_empty() is False

    with database.session_factory() as session:
        assert session.scalar(select(func.count(User.id))) == 1
        assert session.scalar(select(func.count()).select_from(TicketHistory)) == 0

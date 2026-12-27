"""Fork databases that applied the early v2.4.0 bundle keep their request-log
statuses and receive the bundle's later steps."""

from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config

_TABLES = ("model_usage_details", "model_usage_details_archive")
# id, status_code (the fork's full HTTP status), completed
_ROWS = [(1, 429, True), (2, None, True), (3, None, False), (4, 204, True)]


@pytest.fixture
def early_bundle_database(tmp_path):
    (tmp_path / "env.py").write_text(
        "from alembic import context\n"
        "connection = context.config.attributes['connection']\n"
        "context.configure(connection=connection)\n"
        "with context.begin_transaction():\n"
        "    context.run_migrations()\n"
    )
    cfg = Config()
    cfg.set_main_option("script_location", str(tmp_path))
    cfg.set_main_option(
        "version_locations",
        str(Path(__file__).resolve().parents[2] / "gpustack/migrations/versions"),
    )
    engine = sa.create_engine("sqlite://")
    with engine.begin() as connection:
        for table in _TABLES:
            connection.execute(
                sa.text(
                    f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, "
                    "status_code INTEGER, completed BOOLEAN, "
                    "consumer_principal_id INTEGER, user_id INTEGER, date DATE)"
                )
            )
            for row in _ROWS:
                connection.execute(
                    sa.text(
                        f"INSERT INTO {table} (id, status_code, completed) "
                        "VALUES (:id, :status, :completed)"
                    ),
                    dict(zip(("id", "status", "completed"), row)),
                )
        # Applied by the early bundle; ``env`` was folded in later.
        connection.execute(sa.text("CREATE TABLE benchmarks (id INTEGER PRIMARY KEY)"))
        cfg.attributes["connection"] = connection
        command.stamp(cfg, "df313c7457ea")
        yield cfg, connection
    engine.dispose()


def _statuses(connection, table):
    return connection.execute(
        sa.text(f"SELECT id, http_status, status_code FROM {table} ORDER BY id")
    ).all()


def test_split_keeps_reported_statuses_and_repair_backfills_outcomes(
    early_bundle_database,
):
    cfg, connection = early_bundle_database
    command.upgrade(cfg, "8d1e4a6b2c73")

    for table in _TABLES:
        # Reported statuses move to http_status; unreported ones stay NULL there
        # and get upstream's outcome derived from ``completed``.
        assert _statuses(connection, table) == [
            (1, 429, 500),
            (2, None, 200),
            (3, None, 500),
            (4, 204, 200),
        ]
        columns = {c["name"] for c in sa.inspect(connection).get_columns(table)}
        assert {"request_path", "request_method", "tags"} <= columns
    assert "env" in {
        c["name"] for c in sa.inspect(connection).get_columns("benchmarks")
    }


def test_repaired_databases_receive_columns_folded_in_later(early_bundle_database):
    cfg, connection = early_bundle_database
    for table in ("models", "model_instances"):
        connection.execute(sa.text(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY)"))
        connection.execute(sa.text(f"INSERT INTO {table} VALUES (1)"))
    # The first repair ran before upstream added these columns to the bundle.
    command.stamp(cfg, "8d1e4a6b2c73")
    command.upgrade(cfg, "5c7a0e9d3b16")

    assert connection.execute(
        sa.text("SELECT id, scheduler_validation, volume_mounts FROM models")
    ).all() == [(1, None, None)]
    assert connection.execute(
        sa.text("SELECT id, scheduler_validation_result FROM model_instances")
    ).all() == [(1, None)]


def test_session_repair_creates_table_and_preserves_revocations(early_bundle_database):
    cfg, connection = early_bundle_database
    command.stamp(cfg, "2f5782742ffd")
    command.upgrade(cfg, "76af3bc8e2d1")
    connection.execute(
        sa.text(
            "INSERT INTO revoked_sessions (sid, expires_at) "
            "VALUES ('logged-out', '2030-01-01 00:00:00')"
        )
    )

    # The bundle owns the table. Rolling back only the repair must not
    # make a logged-out session valid again.
    command.downgrade(cfg, "2f5782742ffd")
    command.upgrade(cfg, "76af3bc8e2d1")
    assert connection.execute(sa.text("SELECT sid FROM revoked_sessions")).all() == [
        ("logged-out",)
    ]
    indexes = sa.inspect(connection).get_indexes("revoked_sessions")
    assert any(index["column_names"] == ["expires_at"] for index in indexes)


def test_downgrade_restores_the_full_status(early_bundle_database):
    cfg, connection = early_bundle_database
    command.upgrade(cfg, "8d1e4a6b2c73")
    command.downgrade(cfg, "df313c7457ea")

    for table in _TABLES:
        assert "http_status" not in {
            c["name"] for c in sa.inspect(connection).get_columns(table)
        }
        assert connection.execute(
            sa.text(f"SELECT id, status_code FROM {table} ORDER BY id")
        ).all() == [(1, 429), (2, 200), (3, 500), (4, 204)]

"""While 0003 stays applied, an ordinary insert does not reuse the id of a user deleted since (#103).

So that user's old token stays refused. The tests named `test_limit_...` record the limits: the
cases where an id does come back, and that code without 0003 cannot migrate a database that has it.

A test that uses a database runs on both kinds unless it carries `SQLITE_INTERNALS`. On SQLite the
rule is `AUTOINCREMENT` on `users` (migration 0003); on Postgres the ids come from a sequence and
0003 does nothing. An "old token" is a real token, inside its 8 hours, of a user who was then deleted.

Users are inserted without an id, except in the test of an insert that names one: on Postgres such
an insert does not move the sequence.
"""

import importlib.util
import io
import shutil
import time

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from backend_support import TEST_TOKEN_SECRET
from data_support import (
    SEED_PASSWORDS,
    db_url,  # noqa: F401
    insert_audit_row,
    insert_case,
    insert_note,
    insert_user,
    isolated_database_env,  # noqa: F401
    no_default_database_file,  # noqa: F401
)
from db_target import SQLITE_INTERNALS, copy_of, empty_database_url, is_postgres, new_template_url
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text
from sqlalchemy.dialects import sqlite
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.schema import CreateTable
from test_data_migrations import table_rows, version_rows

from socboard import database, migrate, seed, tokens
from socboard.app import create_app
from socboard.models import Alert, AuditEntry, Case, Note, User

SESSION_EXPIRED = {"code": "unauthorized", "message": "Your session has expired. Please sign in again."}


def run(url, action):
    """`action(conn)` in one transaction, on an engine with the application's own settings."""
    engine = database.create_db_engine(url)
    try:
        with engine.begin() as conn:
            return action(conn)
    finally:
        engine.dispose()


def add_user(url, role="analyst"):
    return run(url, lambda conn: insert_user(conn, role=role))


def delete_user(url, user_id):
    deleted = run(url, lambda conn: conn.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id}).rowcount)
    assert deleted == 1


def client_for(url):
    return TestClient(create_app({"SOCBOARD_TOKEN_SECRET": TEST_TOKEN_SECRET, database.ENV_NAME: url}))


def bearer(user_id):
    return {"Authorization": f"Bearer {tokens.create_token(user_id, TEST_TOKEN_SECRET, now=time.time())}"}


def get_users(client, headers):
    return client.get("/api/users", headers=headers)


def get_closed_cases(client, headers):
    """A Lead-only route."""
    return client.get("/api/cases", params={"status": "Closed"}, headers=headers)


def data_rows(url):
    """Every row of every table that holds or names a user, and of `alerts`."""
    tables = [model.__table__ for model in (User, Case, Note, AuditEntry, Alert)]
    return run(
        url,
        lambda conn: {t.name: [tuple(row) for row in conn.execute(select(t).order_by(t.c.id))] for t in tables},
    )


def users_sql(url):
    """The stored SQL of the `users` table (SQLite)."""
    return run(
        url,
        lambda conn: conn.exec_driver_sql("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'users'").scalar_one(),
    )


@pytest.fixture(scope="module")
def template_0002(tmp_path_factory):
    """A database at 0002 with the three seeded users, and cases, notes and audit entries of the two Analysts.

    Built once and copied for each test, because hashing the seed passwords is slow.
    """
    url = new_template_url(tmp_path_factory.mktemp("template-0002"))
    migrate.upgrade(url, "0002")
    assert seed.main({database.ENV_NAME: url, **SEED_PASSWORDS}) == 0

    def fill(conn):
        analyst_a, analyst_b, _lead = conn.execute(select(User.id).order_by(User.id)).scalars()
        for owner in (analyst_a, analyst_b, None):
            case_id = insert_case(conn, owner_id=owner)
            insert_audit_row(conn, case_id=case_id, actor_id=None, action="ingested")
            if owner is not None:
                insert_audit_row(conn, case_id=case_id, actor_id=owner)
                insert_note(conn, case_id=case_id, author_id=owner)

    run(url, fill)
    return url


@pytest.fixture
def populated_0002(template_0002, tmp_path):
    return copy_of(template_0002, tmp_path)


# --- the reported case ------------------------------------------------------------------------


def test_a_deleted_users_token_is_refused_after_a_new_user_is_created(db_url):  # noqa: F811
    migrate.upgrade(db_url)
    client = client_for(db_url)
    add_user(db_url)
    old_id = add_user(db_url)
    old_token = bearer(old_id)
    assert get_users(client, old_token).status_code == 200

    delete_user(db_url, old_id)
    new_id = add_user(db_url, role="lead")

    assert new_id > old_id
    for response in (get_users(client, old_token), get_closed_cases(client, old_token)):
        assert response.status_code == 401
        assert response.json() == SESSION_EXPIRED
        assert response.headers["www-authenticate"] == "Bearer"
    for response in (get_users(client, bearer(new_id)), get_closed_cases(client, bearer(new_id))):
        assert response.status_code == 200


def test_three_rounds_of_delete_and_insert_never_repeat_an_id(db_url):  # noqa: F811
    migrate.upgrade(db_url)
    seen = [add_user(db_url), add_user(db_url)]
    for _ in range(3):
        delete_user(db_url, seen[-1])
        new_id = add_user(db_url, role="lead")
        assert new_id not in seen
        seen.append(new_id)


def test_limit_an_insert_that_names_a_deleted_users_id_is_not_refused(db_url):  # noqa: F811
    # Not wanted behaviour: a recorded limit (the decision record, Limits). Nothing refuses this.
    migrate.upgrade(db_url)
    client = client_for(db_url)
    old_id = add_user(db_url)
    old_token = bearer(old_id)
    delete_user(db_url, old_id)
    assert get_users(client, old_token).status_code == 401

    named = {"id": old_id, "username": "named-id", "display_name": "N", "role": "lead", "password_hash": "x"}
    run(db_url, lambda conn: conn.execute(User.__table__.insert().values(**named)))

    assert get_users(client, old_token).status_code == 200
    assert get_closed_cases(client, old_token).status_code == 200


# --- the table text: Alembic's comparison does not see AUTOINCREMENT ----------------------------


@SQLITE_INTERNALS
def test_every_new_database_has_the_same_users_table_with_autoincrement(tmp_path):
    texts = set()
    for number in range(20):
        url = empty_database_url(tmp_path, f"run{number}.db")
        migrate.upgrade(url)
        texts.add(users_sql(url))
    assert len(texts) == 1
    assert "AUTOINCREMENT" in texts.pop()


def test_the_model_would_create_users_with_autoincrement():
    assert "AUTOINCREMENT" in str(CreateTable(User.__table__).compile(dialect=sqlite.dialect()))


# --- migration 0003: the data it keeps, interrupted runs, the downgrade, Postgres, older code -----


def test_the_migration_keeps_every_row_and_every_other_table(populated_0002):
    url = populated_0002
    rows, schema = data_rows(url), table_rows(url)
    assert {name: len(found) for name, found in rows.items()} == {
        "users": 3, "cases": 3, "notes": 2, "audit_entries": 5, "alerts": 3,
    }

    migrate.upgrade(url)

    assert [row[0] for row in version_rows(url)] == ["0003"]
    assert data_rows(url) == rows
    after = table_rows(url)
    if is_postgres():
        assert after == schema
    else:
        # Triggers, indexes, foreign keys and AUTOINCREMENT of the other tables are in these texts.
        assert [row for row in after if row[2] != "users"] == [row for row in schema if row[2] != "users"]
        assert run(url, lambda conn: conn.exec_driver_sql("PRAGMA foreign_key_check").all()) == []
    assert not [row for row in after if "ON DELETE" in (row[3] or "").upper()]

    migrate.upgrade(url)  # a second run changes nothing
    assert (data_rows(url), table_rows(url)) == (rows, after)


def test_the_migrated_users_table_keeps_its_constraints_and_references(populated_0002):
    url = populated_0002
    migrate.upgrade(url)

    def read(conn):
        found = inspect(conn)
        references = {
            (table, key["constrained_columns"][0], key["referred_columns"][0])
            for table in ("cases", "notes", "audit_entries")
            for key in found.get_foreign_keys(table)
            if key["referred_table"] == "users"
        }
        uniques = [(key["name"], key["column_names"]) for key in found.get_unique_constraints("users")]
        return references, uniques, [check["name"] for check in found.get_check_constraints("users")]

    references, uniques, checks = run(url, read)
    assert references == {
        ("cases", "owner_id", "id"), ("notes", "author_id", "id"), ("audit_entries", "actor_id", "id"),
    }
    assert uniques == [("uq_users_username", ["username"])]
    assert checks == ["ck_users_role"]
    for bad in ({"username": "lead"}, {"role": "admin"}):
        with pytest.raises(IntegrityError):
            run(url, lambda conn, bad=bad: insert_user(conn, **bad))


def test_the_highest_seeded_id_is_not_reused_after_the_migration(populated_0002):
    url = populated_0002
    highest = max(row[0] for row in data_rows(url)["users"])
    migrate.upgrade(url)
    if not is_postgres():
        sequence = "SELECT seq FROM sqlite_sequence WHERE name = 'users'"
        assert run(url, lambda conn: conn.exec_driver_sql(sequence).scalar_one()) == highest
    delete_user(url, highest)
    assert add_user(url) > highest


def test_a_downgrade_and_an_upgrade_keep_every_row(populated_0002):
    url = populated_0002
    migrate.upgrade(url)
    rows, schema = data_rows(url), table_rows(url)

    migrate.downgrade(url, "0002")
    assert data_rows(url) == rows
    if not is_postgres():
        assert "AUTOINCREMENT" not in users_sql(url)

    migrate.upgrade(url)
    assert (data_rows(url), table_rows(url)) == (rows, schema)


@SQLITE_INTERNALS
@pytest.mark.parametrize("step", ["upgrade", "downgrade"])
def test_a_table_left_by_an_interrupted_run_does_not_stop_the_next_one(populated_0002, tmp_path, step):
    clean, interrupted = populated_0002, copy_of(populated_0002, tmp_path, "interrupted.db")
    rows = data_rows(clean)
    for url in (clean, interrupted):
        if step == "downgrade":
            migrate.upgrade(url)
        if url == interrupted:
            run(url, lambda conn: conn.execute(text("CREATE TABLE users_new (id INTEGER NOT NULL)")))
        getattr(migrate, step)(url, "0003" if step == "upgrade" else "0002")
    assert data_rows(interrupted) == rows
    assert table_rows(interrupted) == table_rows(clean)  # the same `users` text, and no `users_new`
    assert version_rows(interrupted) == version_rows(clean)


@SQLITE_INTERNALS
def test_a_leftover_table_is_kept_when_users_is_missing(populated_0002):
    # No interrupted run gives this state (its drop and rename are one transaction); a manual edit can.
    url = populated_0002
    run(url, lambda conn: conn.execute(text("CREATE TABLE users_new AS SELECT * FROM users")))
    engine = database.create_db_engine(url)
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
            conn.exec_driver_sql("DROP TABLE users")
            conn.commit()
    finally:
        engine.dispose()
    with pytest.raises(OperationalError):
        migrate.upgrade(url)
    assert run(url, lambda conn: conn.exec_driver_sql("SELECT count(*) FROM users_new").scalar_one()) == 3


@SQLITE_INTERNALS
def test_limit_after_a_downgrade_an_id_can_be_reused(db_url):  # noqa: F811
    migrate.upgrade(db_url)
    migrate.downgrade(db_url, "0002")
    user_id = add_user(db_url)
    delete_user(db_url, user_id)
    assert add_user(db_url) == user_id


def rendered_0003(dialect_name, step):
    """The SQL text 0003's `upgrade` or `downgrade` emits for `dialect_name`, with no server."""
    path = migrate.SCRIPT_LOCATION / "versions" / "0003_user_ids_never_reused.py"
    spec = importlib.util.spec_from_file_location("migration_0003_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    buffer = io.StringIO()
    context = MigrationContext.configure(dialect_name=dialect_name, opts={"as_sql": True, "output_buffer": buffer})
    with Operations.context(context):
        getattr(module, step)()
    return buffer.getvalue()


def test_0003_emits_nothing_on_postgres():
    assert rendered_0003("postgresql", "upgrade") == ""
    assert rendered_0003("postgresql", "downgrade") == ""
    # The control: the same helper does see what 0003 emits on SQLite.
    assert "AUTOINCREMENT" in rendered_0003("sqlite", "upgrade")
    assert "CREATE TABLE users_new" in rendered_0003("sqlite", "downgrade")


def test_limit_code_without_0003_cannot_migrate_a_database_that_has_it(populated_0002, tmp_path, monkeypatch, capsys):
    url = populated_0002
    migrate.upgrade(url)
    before = data_rows(url), table_rows(url), version_rows(url)
    older = tmp_path / "older"
    shutil.copytree(migrate.SCRIPT_LOCATION, older, ignore=shutil.ignore_patterns("__pycache__", "0003_*"))
    monkeypatch.setattr(migrate, "SCRIPT_LOCATION", older)

    assert migrate.main({database.ENV_NAME: url}) == 1

    assert "the migration failed (CommandError)" in capsys.readouterr().err
    assert (data_rows(url), table_rows(url), version_rows(url)) == before


# --- tokens issued before the migration -----------------------------------------------------------


def test_a_token_from_before_the_migration_still_works(populated_0002):
    url = populated_0002
    user_id = data_rows(url)["users"][0][0]
    token = bearer(user_id)
    assert get_users(client_for(url), token).status_code == 200
    migrate.upgrade(url)
    assert get_users(client_for(url), token).status_code == 200


@SQLITE_INTERNALS
def test_limit_an_id_reused_before_the_migration_is_not_repaired(db_url):  # noqa: F811
    migrate.upgrade(db_url, "0002")
    old_id = add_user(db_url)
    old_token = bearer(old_id)
    delete_user(db_url, old_id)
    assert add_user(db_url, role="lead") == old_id
    migrate.upgrade(db_url)
    assert get_users(client_for(db_url), old_token).status_code == 200


@SQLITE_INTERNALS
@pytest.mark.parametrize("applied", ["for the first time", "again after a downgrade"])
def test_limit_an_id_deleted_before_0003_is_applied_can_go_to_a_new_user_after_it(db_url, applied):  # noqa: F811
    # Not wanted behaviour: 0003 starts from the highest id that still exists (the decision record, Limits).
    migrate.upgrade(db_url, "0002" if applied == "for the first time" else "0003")
    client = client_for(db_url)
    add_user(db_url)
    old_id = add_user(db_url)
    old_token = bearer(old_id)
    delete_user(db_url, old_id)
    if applied == "again after a downgrade":
        migrate.downgrade(db_url, "0002")
    migrate.upgrade(db_url)
    assert get_closed_cases(client, old_token).status_code == 401

    assert add_user(db_url, role="lead") == old_id
    assert get_closed_cases(client, old_token).status_code == 200

    # The id was given out once more. This delete happens while 0003 is applied, so it is not reused.
    delete_user(db_url, old_id)
    assert add_user(db_url, role="lead") > old_id
    assert get_closed_cases(client, old_token).status_code == 401


# --- the audit trail ------------------------------------------------------------------------------


def test_a_refused_delete_of_an_actor_leaves_the_audit_trail_naming_them(populated_0002):
    url = populated_0002
    migrate.upgrade(url)
    rows = data_rows(url)
    actor_id, username = rows["users"][0][:2]
    lead_id = rows["users"][2][0]
    case_id = next(row[0] for row in rows["cases"] if row[4] == actor_id)
    client = client_for(url)

    def actors():
        response = client.get(f"/api/cases/{case_id}/audit", headers=bearer(lead_id))
        assert response.status_code == 200
        return [entry["actor"] if entry["actor"] == "system" else entry["actor"]["username"] for entry in response.json()]

    assert actors() == ["system", username]
    # The actor also owns a case and wrote a note; free them of both, so only the audit entry is left.
    run(url, lambda conn: conn.execute(text("UPDATE cases SET owner_id = NULL")))
    run(url, lambda conn: conn.execute(text("DELETE FROM notes")))
    with pytest.raises(IntegrityError):
        delete_user(url, actor_id)
    assert actors() == ["system", username]

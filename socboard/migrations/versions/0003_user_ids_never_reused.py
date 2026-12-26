"""`AUTOINCREMENT` on `users`: while 0003 stays applied, SQLite does not reuse an id deleted since (#103).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-26

SQLite only. Without `AUTOINCREMENT` SQLite gives a new row the id of a deleted highest-id user, and
a token names its user by id alone. On Postgres the ids come from a sequence, so this revision emits
nothing there.

Limit: the count starts from the highest id that still exists, so a higher id that was deleted before
this revision was applied (or applied again after a downgrade) can still go to a new user after it.

SQLite cannot add the keyword to an existing table, so the table is rebuilt: new table, copy with
the ids, drop, rename. `socboard/migrate.py` switches foreign keys off for the run and checks them
afterwards. Not Alembic's batch mode: it writes the constraints in an order that changes between
runs. Alembic's autogenerate does not see `AUTOINCREMENT`; `tests/test_user_ids.py` reads it.
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def _rebuild_users(*, autoincrement: bool) -> None:
    if op.get_context().dialect.name != "sqlite":
        return
    # An interrupted run can leave `users_new` behind: the driver commits its CREATE on its own. The
    # copy, drop and rename below are one transaction, so `users` still holds every row then. The
    # SELECT fails when `users` is missing, so the leftover is never dropped as the only copy.
    op.execute("SELECT id FROM users WHERE 0")
    op.drop_table("users_new", if_exists=True)
    op.create_table(
        "users_new",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.CheckConstraint("role IN ('analyst', 'lead')", name=op.f("ck_users_role")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("username", name=op.f("uq_users_username")),
        sqlite_autoincrement=autoincrement,
    )
    op.execute(
        "INSERT INTO users_new (id, username, display_name, role, password_hash) "
        "SELECT id, username, display_name, role, password_hash FROM users"
    )
    op.drop_table("users")
    op.rename_table("users_new", "users")


def upgrade() -> None:
    _rebuild_users(autoincrement=True)


def downgrade() -> None:
    _rebuild_users(autoincrement=False)

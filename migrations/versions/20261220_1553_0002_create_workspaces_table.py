"""Create the workspaces table (identity context).

owner_id has no foreign key yet: the users table does not exist until GitHub sign-in lands.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-20
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE workspaces (
            id          uuid PRIMARY KEY,
            name        varchar(80) NOT NULL CHECK (length(btrim(name)) > 0),
            owner_id    uuid NOT NULL,
            created_at  timestamptz NOT NULL
        )
        """
    )
    op.execute("CREATE INDEX ix_workspaces_owner_id ON workspaces (owner_id)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS workspaces")

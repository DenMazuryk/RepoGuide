"""Create repositories table (sources context).

workspace_id has no foreign key: workspaces belong to the identity context, and contexts share no
tables. connected_by has none either, as the users table does not exist yet.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-20
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE repositories (
            id              uuid PRIMARY KEY,
            workspace_id    uuid NOT NULL,
            full_name       varchar(140) NOT NULL CHECK (length(btrim(full_name)) > 0),
            default_branch  varchar(255) NOT NULL CHECK (length(btrim(default_branch)) > 0),
            connected_by    uuid NOT NULL,
            connected_at    timestamptz NOT NULL
        )
        """
    )
    # GitHub repo names are case-insensitive, so one workspace can't connect Foo/Bar and foo/bar.
    op.execute(
        "CREATE UNIQUE INDEX ux_repositories_workspace_id_full_name "
        "ON repositories (workspace_id, lower(full_name))"
    )
    op.execute("CREATE INDEX ix_repositories_connected_by ON repositories (connected_by)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS repositories")

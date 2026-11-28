"""initial schema

Revision ID: 7fbaaf0db3e2
Revises:
Create Date: 2026-11-28 17:18:18.369610

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "7fbaaf0db3e2"  # pragma: allowlist secret
down_revision = None
branch_labels = None
depends_on = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _indexes(table: str) -> set[str]:
    if table not in _tables():
        return set()
    return {index["name"] for index in sa.inspect(op.get_bind()).get_indexes(table)}


def _create_table(name: str, *columns: sa.Column, **kwargs) -> None:
    """Create a table only when absent.

    Databases created by the old ``Base.metadata.create_all()`` path already
    have the core tables but no alembic_version. This makes the initial
    migration safe to run against them: only the new tables are added.
    """
    if name not in _tables():
        op.create_table(name, *columns, **kwargs)


def _create_index(table: str, name: str, columns: list[str], unique: bool = False) -> None:
    if name not in _indexes(table):
        with op.batch_alter_table(table) as batch_op:
            batch_op.create_index(name, columns, unique=unique)


def upgrade() -> None:
    _create_table(
        "notes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    _create_table(
        "tags",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    _create_index("tags", "ix_tags_name", ["name"], unique=True)

    _create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    _create_index("users", "ix_users_username", ["username"], unique=True)

    _create_table(
        "note_embeddings",
        sa.Column("note_id", sa.Integer(), nullable=False),
        sa.Column("vector_json", sa.Text(), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["note_id"], ["notes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("note_id"),
    )
    _create_table(
        "note_tags",
        sa.Column("note_id", sa.Integer(), nullable=False),
        sa.Column("tag_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["note_id"], ["notes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("note_id", "tag_id"),
    )
    _create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    _create_index("refresh_tokens", "ix_refresh_tokens_token_hash", ["token_hash"], unique=True)
    _create_index("refresh_tokens", "ix_refresh_tokens_user_id", ["user_id"])


def downgrade() -> None:
    with op.batch_alter_table("refresh_tokens") as batch_op:
        batch_op.drop_index("ix_refresh_tokens_user_id")
        batch_op.drop_index("ix_refresh_tokens_token_hash")
    op.drop_table("refresh_tokens")
    op.drop_table("note_tags")
    op.drop_table("note_embeddings")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_username")
    op.drop_table("users")
    with op.batch_alter_table("tags") as batch_op:
        batch_op.drop_index("ix_tags_name")
    op.drop_table("tags")
    op.drop_table("notes")

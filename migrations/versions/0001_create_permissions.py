"""create permissions table

Revision ID: 0001_create_permissions
Revises:
Create Date: 2026-12-09

需求原文表结构：code(主键) / domain / name / description / is_sensitive / created_at。
仅建表，不灌数据：种子走 python -m app.permissions.seed（便于跨环境重复执行）。
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_create_permissions"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "permissions",
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("domain", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("is_sensitive", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("code"),
    )
    op.create_index("ix_permissions_domain", "permissions", ["domain"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_permissions_domain", table_name="permissions")
    op.drop_table("permissions")

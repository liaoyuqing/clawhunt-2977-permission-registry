"""ORM 模型：permissions 为全局系统字典表（非租户业务表）。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, false, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """声明式基类，Alembic target_metadata 指向它。"""


class Permission(Base):
    """权限点字典。

    需求原文表结构：code(主键) / domain / name / description / is_sensitive / created_at。
    permissions 是全平台共享的静态字典，不属于任何租户，故不带 org_id/site_id
    等业务表字段（见 README「已知边界」）。
    """

    __tablename__ = "permissions"

    code: Mapped[str] = mapped_column(String(64), primary_key=True)
    domain: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_sensitive: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<Permission {self.code} sensitive={self.is_sensitive}>"

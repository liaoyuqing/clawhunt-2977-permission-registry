"""启动时的代码注册表 <-> 数据库双向一致性校验。

规则（需求原文）：
  * DB 有、代码没有  -> WARNING 列出该 code，**不删除**记录；
  * 代码有、DB 没有  -> WARNING 列出该 code，并（默认）自动插入补齐。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Permission
from app.permissions.registry import PERMISSION_BY_CODE

LOGGER_NAME = "app.permissions.drift"
logger = logging.getLogger(LOGGER_NAME)


@dataclass(frozen=True)
class DriftReport:
    """一次校验的结果；字段均为排序后的 code 元组。"""

    db_only: tuple[str, ...] = ()
    code_only: tuple[str, ...] = ()
    auto_inserted: tuple[str, ...] = ()
    db_total: int = 0

    @property
    def has_db_only(self) -> bool:
        return bool(self.db_only)

    @property
    def has_code_only(self) -> bool:
        return bool(self.code_only)

    @property
    def is_consistent(self) -> bool:
        return not self.db_only and not self.code_only

    def as_dict(self) -> dict[str, object]:
        return {
            "db_only": list(self.db_only),
            "code_only": list(self.code_only),
            "auto_inserted": list(self.auto_inserted),
            "db_total": self.db_total,
            "consistent": self.is_consistent,
        }


def check_registry_drift(
    session: Session,
    *,
    auto_insert: bool = True,
    log: logging.Logger | None = None,
) -> DriftReport:
    """比对 DB 与代码注册表；返回漂移报告。auto_insert=True 补齐缺失的 code。"""
    log = log or logger
    db_codes = tuple(sorted(code for (code,) in session.execute(select(Permission.code)).all()))
    db_set = set(db_codes)
    registry_set = set(PERMISSION_BY_CODE)

    db_only = tuple(sorted(db_set - registry_set))
    code_only = tuple(sorted(registry_set - db_set))

    for code in db_only:
        log.warning(
            "permission registry drift: code=%s exists in DB but is not declared in code registry; "
            "record kept as-is (not deleted)",
            code,
        )

    auto_inserted: list[str] = []
    for code in code_only:
        perm = PERMISSION_BY_CODE[code]
        if auto_insert:
            session.add(
                Permission(
                    code=perm.code,
                    domain=perm.domain,
                    name=perm.name,
                    description=perm.description,
                    is_sensitive=perm.sensitive,
                )
            )
            auto_inserted.append(code)
            log.warning(
                "permission registry drift: code=%s declared in code registry but missing in DB; "
                "inserted automatically",
                code,
            )
        else:
            log.warning(
                "permission registry drift: code=%s declared in code registry but missing in DB; "
                "run `python -m app.permissions.seed` to fix",
                code,
            )

    if auto_inserted:
        session.flush()

    total = len(db_codes) + len(auto_inserted)
    if not db_only and not code_only:
        log.info("permission registry consistent: %d permissions", total)
    return DriftReport(
        db_only=db_only,
        code_only=code_only,
        auto_inserted=tuple(auto_inserted),
        db_total=total,
    )


def verify_on_startup(session: Session, *, auto_insert: bool = True) -> DriftReport:
    """FastAPI 启动钩子调用的薄封装（保留命名便于测试与文档引用）。"""
    return check_registry_drift(session, auto_insert=auto_insert)

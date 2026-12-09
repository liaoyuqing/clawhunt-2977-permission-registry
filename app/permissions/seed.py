"""种子脚本：把代码注册表写入 permissions 表（幂等）。

用法：
    python -m app.permissions.seed                   # 自动建表（仅 SQLite/开发）+ 写入
    python -m app.permissions.seed --no-create-schema
"""
from __future__ import annotations

import argparse
import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import create_db_engine, create_session_factory, get_engine
from app.models import Base, Permission
from app.permissions.registry import PERMISSIONS


def seed_permissions(session: Session, *, update_existing: bool = False) -> dict[str, object]:
    """幂等写入：只插入缺失的 code；update_existing=True 时同步修正已有行。"""
    existing = {code for (code,) in session.execute(select(Permission.code)).all()}
    inserted: list[str] = []
    updated: list[str] = []
    for perm in PERMISSIONS:
        if perm.code in existing:
            if update_existing:
                row = session.get(Permission, perm.code)
                assert row is not None
                row.name = perm.name
                row.domain = perm.domain
                row.description = perm.description
                row.is_sensitive = perm.sensitive
                updated.append(perm.code)
            continue
        session.add(
            Permission(
                code=perm.code,
                domain=perm.domain,
                name=perm.name,
                description=perm.description,
                is_sensitive=perm.sensitive,
            )
        )
        inserted.append(perm.code)
    session.flush()
    total = session.execute(select(func.count()).select_from(Permission)).scalar_one()
    return {
        "inserted": inserted,
        "updated": updated,
        "unchanged": [p.code for p in PERMISSIONS if p.code in existing],
        "total": int(total),
    }


def ensure_schema(engine=None) -> None:
    """开发/测试便利：直接 create_all；生产用 Alembic（见 README）。"""
    Base.metadata.create_all(engine or get_engine())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.permissions.seed")
    parser.add_argument("--no-create-schema", action="store_true")
    parser.add_argument("--update-existing", action="store_true")
    args = parser.parse_args(argv)

    engine = create_db_engine()
    if not args.no_create_schema:
        ensure_schema(engine)
    factory = create_session_factory(engine)
    with factory() as session:
        result = seed_permissions(session, update_existing=args.update_existing)
        session.commit()
    payload = {
        "inserted": len(result["inserted"]),
        "updated": len(result["updated"]),
        "unchanged": len(result["unchanged"]),
        "total": result["total"],
    }
    print("seed.ok " + json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI 入口
    raise SystemExit(main())

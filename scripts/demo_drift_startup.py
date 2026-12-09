#!/usr/bin/env python
"""AC3 取证脚本：真实走一遍启动钩子，验证「DB 多一行 -> WARNING + 不删除」。

步骤：临时 SQLite -> 建表 -> 种子 36 条 -> 直接插入代码未声明的 iam.legacy.purge
      -> 调用 app.main._startup_registry_check()（uvicorn 启动时同一个函数）
      -> 打印日志与行数。
"""
from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

LEGACY_CODE = "iam.legacy.purge"


def main() -> int:
    tmpdir = Path(tempfile.mkdtemp(prefix="drift-2977-"))
    db_path = tmpdir / "app.db"
    os.environ["APP_DATABASE_URL"] = "sqlite:///" + db_path.as_posix()
    os.environ["APP_AUTO_CREATE_SCHEMA"] = "1"
    os.environ["APP_PERMISSION_DRIFT_AUTO_INSERT"] = "1"

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
        force=True,
    )

    from sqlalchemy import func, select

    from app.db import create_session_factory, get_engine
    from app.main import _startup_registry_check
    from app.models import Base, Permission
    from app.permissions.seed import seed_permissions

    engine = get_engine()
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory() as session:
        seeded = seed_permissions(session)
        session.commit()
    print(f"demo.step=seed-36 inserted={len(seeded['inserted'])} total={seeded['total']}")

    with factory() as session:
        session.add(
            Permission(
                code=LEGACY_CODE,
                domain="iam",
                name="遗留数据清理",
                description="仅存在于数据库的历史权限点，用于验证漂移告警",
                is_sensitive=True,
            )
        )
        session.commit()
    print(f"demo.step=insert-db-only-code code={LEGACY_CODE}")
    print("demo.step=call-startup-hook app.main._startup_registry_check()")

    _startup_registry_check()

    with factory() as session:
        kept = session.get(Permission, LEGACY_CODE) is not None
        total = session.execute(select(func.count()).select_from(Permission)).scalar_one()

    print(
        "ac3 machine: "
        + json.dumps(
            {
                "hook": "app.main._startup_registry_check",
                "code": LEGACY_CODE,
                "row_kept": kept,
                "total_after": int(total),
                "expected_total": 37,
            },
            ensure_ascii=False,
        )
    )
    return 0 if kept and int(total) == 37 else 1


if __name__ == "__main__":
    raise SystemExit(main())

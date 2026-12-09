"""AC3：DB 多出代码未声明的权限点 -> WARNING 且记录不被删除。"""
from __future__ import annotations

import json
import logging

from sqlalchemy import func, select

from app.models import Permission
from app.permissions.drift import check_registry_drift
from app.permissions.seed import seed_permissions

from conftest import run_python

LEGACY_CODE = "iam.legacy.purge"


def test_db_only_code_warns_and_is_kept(db_session, caplog) -> None:
    seed_permissions(db_session)
    db_session.add(
        Permission(
            code=LEGACY_CODE,
            domain="iam",
            name="遗留数据清理",
            description="仅存在于数据库的历史权限点",
            is_sensitive=True,
        )
    )
    db_session.commit()

    caplog.set_level(logging.WARNING, logger="app.permissions.drift")
    report = check_registry_drift(db_session, auto_insert=True)
    db_session.commit()

    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    matched = [m for m in warnings if LEGACY_CODE in m]
    assert matched, f"expected a WARNING mentioning {LEGACY_CODE}, got {warnings}"
    assert "not deleted" in matched[0]

    row = db_session.get(Permission, LEGACY_CODE)
    assert row is not None, "extra DB record must not be deleted"
    total = db_session.execute(select(func.count()).select_from(Permission)).scalar_one()
    assert total == 37
    assert report.db_only == (LEGACY_CODE,)

    print(f"ac3 machine warning_line={matched[0]!r}")
    print(
        "ac3 machine: "
        + json.dumps(
            {
                "db_only": list(report.db_only),
                "warning_contains_code": True,
                "row_kept": row is not None,
                "total_after_check": int(total),
            },
            ensure_ascii=False,
        )
    )


def test_missing_code_warns_and_auto_inserts(db_session, caplog) -> None:
    seed_permissions(db_session)
    db_session.delete(db_session.get(Permission, "audit.log.read"))
    db_session.commit()

    caplog.set_level(logging.WARNING, logger="app.permissions.drift")
    report = check_registry_drift(db_session, auto_insert=True)
    db_session.commit()

    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("audit.log.read" in m and "missing in DB" in m for m in warnings), warnings
    assert report.code_only == ("audit.log.read",)
    assert report.auto_inserted == ("audit.log.read",)
    assert db_session.get(Permission, "audit.log.read") is not None


def test_missing_code_without_auto_insert_suggests_seed(db_session, caplog) -> None:
    seed_permissions(db_session)
    db_session.delete(db_session.get(Permission, "event.read"))
    db_session.commit()

    caplog.set_level(logging.WARNING, logger="app.permissions.drift")
    report = check_registry_drift(db_session, auto_insert=False)

    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("python -m app.permissions.seed" in m for m in warnings), warnings
    assert report.auto_inserted == ()
    assert db_session.get(Permission, "event.read") is None


def test_startup_hook_emits_warning_and_keeps_row() -> None:
    """真实进程取证：走 app.main._startup_registry_check()，捕获 stderr/stdout 日志。"""
    proc = run_python(["scripts/demo_drift_startup.py"])
    print(proc.stdout.rstrip())
    assert proc.returncode == 0, proc.stdout + proc.stderr
    combined = proc.stdout + proc.stderr
    assert "WARNING app.permissions.drift" in combined
    assert LEGACY_CODE in combined
    assert '"row_kept": true' in proc.stdout
    assert '"total_after": 37' in proc.stdout
    print("ac3 machine: startup_hook_warning=True")

"""AC1：种子执行后 permissions 恰好 36 条，且 code 全部符合命名正则。"""
from __future__ import annotations

import json
import re

import pytest
from sqlalchemy import select
from sqlalchemy import create_engine as sa_create_engine

from app.permissions.registry import (
    PERMISSION_CODE_RE,
    PERMISSION_CODES,
    PERMISSIONS,
    REQUIRED_PERMISSION_COUNT,
    validate_permission_code,
)
from app.permissions.seed import seed_permissions

from conftest import run_python

INVALID_SAMPLES = [
    "Sales.Quote.Read",        # 大写
    "sales.quote.read!",       # 非法字符
    "sales..read",             # 空段
    "sales quote read",        # 空格分隔
    ".sales.quote.read",       # 前导点
    "sales.quote.read.extra.deep",  # 超过 4 段
    "1sales.read",             # 数字开头
    "",                        # 空串
]


def test_seed_cli_inserts_exactly_36(sqlite_url: str) -> None:
    proc = run_python(["-m", "app.permissions.seed"], env={"APP_DATABASE_URL": sqlite_url})
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout.split("seed.ok ", 1)[1].strip())
    assert payload["total"] == REQUIRED_PERMISSION_COUNT

    engine = sa_create_engine(sqlite_url)
    with engine.connect() as conn:
        rows = conn.exec_driver_sql("SELECT code, name, is_sensitive FROM permissions").fetchall()
    engine.dispose()

    codes = [row[0] for row in rows]
    bad = [code for code in codes if PERMISSION_CODE_RE.match(code) is None]
    assert len(rows) == 36, f"expected 36 rows, got {len(rows)}"
    assert bad == [], f"codes violating naming rule: {bad}"
    assert set(codes) == set(PERMISSION_CODES)
    assert all(row[1] for row in rows), "every permission must carry a Chinese name"
    print(
        "ac1 machine: "
        + json.dumps(
            {
                "seed_cli_exit": proc.returncode,
                "count": len(rows),
                "regex_all_match": not bad,
                "sensitive_count": sum(1 for row in rows if row[2]),
            },
            ensure_ascii=False,
        )
    )


def test_seed_is_idempotent(sqlite_url: str) -> None:
    first = run_python(["-m", "app.permissions.seed"], env={"APP_DATABASE_URL": sqlite_url})
    second = run_python(["-m", "app.permissions.seed"], env={"APP_DATABASE_URL": sqlite_url})
    assert first.returncode == 0 and second.returncode == 0
    payload = json.loads(second.stdout.split("seed.ok ", 1)[1].strip())
    assert payload["inserted"] == 0
    assert payload["total"] == REQUIRED_PERMISSION_COUNT


def test_registry_shape_and_enum_alignment() -> None:
    from app.permissions.registry import PermissionCode

    assert len(PERMISSIONS) == 36
    assert len(PERMISSION_CODES) == len(set(PERMISSION_CODES)) == 36
    assert {member.value for member in PermissionCode} == set(PERMISSION_CODES)
    for perm in PERMISSIONS:
        validate_permission_code(perm.code)
        assert perm.domain == perm.code.split(".")[0]


@pytest.mark.parametrize("sample", INVALID_SAMPLES)
def test_invalid_samples_are_rejected(sample: str) -> None:
    assert PERMISSION_CODE_RE.match(sample) is None
    with pytest.raises(ValueError):
        validate_permission_code(sample)


def test_regex_accepts_valid_range_of_segments() -> None:
    for good in ("sales.quote.read", "event.read", "crm.member.read_basic", "a.b.c.d"):
        assert PERMISSION_CODE_RE.match(good) is not None


def test_seed_writes_sensitive_flags(db_session) -> None:
    from app.models import Permission

    seed_permissions(db_session)
    db_session.commit()
    rows = db_session.execute(select(Permission)).scalars().all()
    sensitive = sorted(row.code for row in rows if row.is_sensitive)
    assert sensitive == [
        "crm.contact.read_sensitive",
        "crm.export",
        "iam.role.assign",
        "sys.config.manage",
    ]
    print(f"ac1 machine: sensitive_codes={sensitive} invalid_samples_rejected={len(INVALID_SAMPLES)}")

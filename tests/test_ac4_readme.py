"""AC4：README 权限点清单表含 code / 名称 / 是否敏感 三列，36 行，与注册表一致。"""
from __future__ import annotations

import json
from pathlib import Path

from app.permissions.registry import PERMISSIONS, PERMISSION_CODES

from conftest import REPO_ROOT, run_python

START_MARKER = "<!-- PERMISSIONS-TABLE:START -->"
END_MARKER = "<!-- PERMISSIONS-TABLE:END -->"


def parse_table(readme: str) -> tuple[list[str], list[list[str]]]:
    lines = readme.splitlines()
    start = lines.index(START_MARKER)
    end = lines.index(END_MARKER)
    block = [line.strip() for line in lines[start + 1 : end] if line.strip().startswith("|")]
    assert len(block) >= 2, "README permission table is missing"
    cells = [[cell.strip() for cell in row.strip("|").split("|")] for row in block]
    return cells[0], cells[2:]


def test_readme_table_shape_and_content() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    header, rows = parse_table(readme)

    assert header == ["code", "名称", "是否敏感"], header
    assert len(rows) == 36, f"expected 36 table rows, got {len(rows)}"
    assert all(len(row) == 3 for row in rows), "every row must have exactly three columns"

    codes = [row[0].strip("`") for row in rows]
    assert len(codes) == len(set(codes)) == 36
    assert set(codes) == set(PERMISSION_CODES)

    sensitive_flags = {row[0].strip("`"): row[2] for row in rows}
    for perm in PERMISSIONS:
        expected = "是" if perm.sensitive else "否"
        assert sensitive_flags[perm.code] == expected, perm.code

    print(
        "ac4 machine: "
        + json.dumps(
            {
                "header": header,
                "rows": len(rows),
                "codes_equal_registry": True,
                "sensitive_flags_ok": True,
            },
            ensure_ascii=False,
        )
    )


def test_readme_table_matches_generator() -> None:
    proc = run_python(["scripts/gen_readme_table.py", "--check"])
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "rows=36" in proc.stdout


def test_readme_documents_how_to_run() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    for needle in (
        "python -m app.permissions.seed",
        "python -m app.permissions.lint",
        "alembic upgrade head",
        "scripts/run_evidence.py",
        "PostgreSQL",
        "SQLite",
    ):
        assert needle in readme, needle


def test_reports_directory_is_referenced() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "reports/ac1-" in readme and "reports/summary.json" in readme

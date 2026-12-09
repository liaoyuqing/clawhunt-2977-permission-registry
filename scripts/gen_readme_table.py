#!/usr/bin/env python
"""从代码注册表生成 README 权限点清单表（36 行），避免手抄漂移。

用法：
    python scripts/gen_readme_table.py            # 就地重写 README 表格块
    python scripts/gen_readme_table.py --check    # 只检查，漂移则非 0 退出
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.permissions.registry import PERMISSIONS  # noqa: E402

START_MARKER = "<!-- PERMISSIONS-TABLE:START -->"
END_MARKER = "<!-- PERMISSIONS-TABLE:END -->"
TABLE_HEADER = ("code", "名称", "是否敏感")


def build_table() -> str:
    lines = [
        "| " + " | ".join(TABLE_HEADER) + " |",
        "| " + " | ".join("---" for _ in TABLE_HEADER) + " |",
    ]
    for perm in PERMISSIONS:
        sensitive = "是" if perm.sensitive else "否"
        lines.append(f"| `{perm.code}` | {perm.name} | {sensitive} |")
    return "\n".join(lines)


def splice(readme: str, table: str) -> str:
    if START_MARKER not in readme or END_MARKER not in readme:
        raise SystemExit(f"README is missing table markers {START_MARKER} / {END_MARKER}")
    head, rest = readme.split(START_MARKER, 1)
    _old, tail = rest.split(END_MARKER, 1)
    return f"{head}{START_MARKER}\n{table}\n{END_MARKER}{tail}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gen_readme_table.py")
    parser.add_argument("--check", action="store_true", help="只校验不写入")
    parser.add_argument("--readme", default=str(REPO_ROOT / "README.md"))
    args = parser.parse_args(argv)

    path = Path(args.readme)
    current = path.read_text(encoding="utf-8")
    generated = build_table()
    expected = splice(current, generated)
    if args.check:
        if current == expected:
            print(f"readme_table.ok rows={len(PERMISSIONS)}")
            return 0
        print("readme_table.drift: README permission table is stale, run scripts/gen_readme_table.py")
        return 1
    if current == expected:
        print(f"readme_table.unchanged rows={len(PERMISSIONS)}")
        return 0
    path.write_text(expected, encoding="utf-8", newline="\n")
    print(f"readme_table.updated rows={len(PERMISSIONS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

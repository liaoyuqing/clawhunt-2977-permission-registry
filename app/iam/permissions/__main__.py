"""python -m app.iam.permissions [lint] -> 转发到 app.permissions.lint。"""
from __future__ import annotations

import sys

from app.permissions.lint import main as lint_main

if __name__ == "__main__":  # pragma: no cover - CLI 入口
    argv = list(sys.argv[1:])
    if argv and argv[0] == "lint":
        argv = argv[1:]
    raise SystemExit(lint_main(argv))

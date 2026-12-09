#!/usr/bin/env python
"""便捷包装：python scripts/permission_lint.py 等价于 python -m app.permissions.lint。"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.permissions.lint import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())

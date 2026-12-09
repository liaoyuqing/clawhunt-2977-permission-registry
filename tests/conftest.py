"""测试基础设施：临时 SQLite + 真实子进程 CLI 调用。"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def subprocess_env(**overrides: str) -> dict[str, str]:
    """子进程环境：固定 UTF-8 输出，并清掉可能污染用例的开关。"""
    env = dict(os.environ)
    env.pop("PERMISSION_LINT_SELFTEST", None)
    env["PYTHONPATH"] = str(REPO_ROOT)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env.update(overrides)
    return env


def run_python(args: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """以仓库根为 cwd 跑一个真实 python 进程（CLI 退出码是证据的一部分）。"""
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(REPO_ROOT),
        env=subprocess_env(**(env or {})),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


@pytest.fixture()
def sqlite_url(tmp_path: Path) -> str:
    return "sqlite:///" + (tmp_path / "app.db").as_posix()


@pytest.fixture()
def engine(tmp_path: Path):
    from app.db import create_db_engine
    from app.models import Base

    eng = create_db_engine("sqlite:///" + (tmp_path / "test.db").as_posix())
    Base.metadata.create_all(eng)
    try:
        yield eng
    finally:
        eng.dispose()


@pytest.fixture()
def db_session(engine):
    from app.db import create_session_factory

    factory = create_session_factory(engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()

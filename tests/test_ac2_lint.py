"""AC2：未声明权限点的路由让 lint 非 0 退出并列出 method + path。"""
from __future__ import annotations

import json

from fastapi import Depends, FastAPI

from app.main import build_app
from app.permissions.deps import PERMISSION_ATTR, require_permission
from app.permissions.lint import lint_app, main as lint_main

from conftest import run_python


def test_committed_app_passes_lint() -> None:
    proc = run_python(["-m", "app.permissions.lint"])
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "RESULT: OK" in proc.stdout
    assert "violations=0" in proc.stdout


def test_undeclared_route_makes_cli_fail() -> None:
    proc = run_python(["-m", "app.permissions.lint"], env={"PERMISSION_LINT_SELFTEST": "1"})
    print(proc.stdout.rstrip())
    assert proc.returncode != 0, "lint must exit non-zero when a route has no permission"
    assert "/api/demo/undeclared" in proc.stdout
    assert "GET /api/demo/undeclared" in proc.stdout
    print(
        "ac2 machine: "
        + json.dumps(
            {
                "exit_code": proc.returncode,
                "stdout_has_route": "/api/demo/undeclared" in proc.stdout,
                "stdout_has_method": "GET /api/demo/undeclared" in proc.stdout,
            },
            ensure_ascii=False,
        )
    )


def test_dynamically_registered_route_is_detected() -> None:
    """在测试里动态注册一条未声明路由，直接对内存 app 跑 lint。"""
    app: FastAPI = build_app(extra_routes=False)

    @app.get("/api/demo/undeclared")
    def demo_undeclared() -> dict[str, bool]:  # pragma: no cover - 只为 lint 提供样本
        return {"ok": True}

    result = lint_app(app)
    listed = [(v.method, v.path) for v in result.violations]
    assert ("GET", "/api/demo/undeclared") in listed
    assert lint_main([], app=app) == 1
    print(f"ac2 machine: dynamic_route_listed=True violations={listed}")


def test_unknown_permission_code_is_violation() -> None:
    app: FastAPI = build_app(extra_routes=False)
    dep = require_permission("front.visitor.read")

    @app.get("/api/demo/unknown-code", dependencies=[Depends(dep)])
    def demo_unknown() -> dict[str, bool]:  # pragma: no cover
        return {"ok": True}

    # 注册表外的声明在 require_permission 构造时就会 RuntimeError；这里用属性注入模拟脏数据。
    setattr(dep, "__permission_code__", "sales.quote.read")
    result = lint_app(app)
    reasons = {v.reason for v in result.violations if v.path == "/api/demo/unknown-code"}
    assert "unknown_permission_code:sales.quote.read" in reasons
    assert getattr(dep, PERMISSION_ATTR) == "sales.quote.read"

"""路由权限声明检查 CLI。

用法：
    python -m app.permissions.lint            # 有人未声明 -> 非 0 退出
    python -m app.permissions.lint --json     # 机器可读

判定口径：遍历 FastAPI 全部 APIRoute，凡不在白名单（/healthz、/api/iam/auth/*）
的路由，其依赖树中必须出现 require_permission(...) 携带的权限点标记；
缺失即违规，并逐条打印 method + path。声明了注册表之外的 code 也算违规。
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field

from fastapi import FastAPI
from fastapi.routing import APIRoute

from app.permissions.deps import PERMISSION_ATTR
from app.permissions.registry import PERMISSION_BY_CODE

#: 完全放行的路径（健康检查、登录/刷新令牌等无主体接口）。
WHITELIST_EXACT: frozenset[str] = frozenset({"/healthz"})
#: 前缀放行（登录、刷新、登出）。
WHITELIST_PREFIXES: tuple[str, ...] = ("/api/iam/auth/",)


def is_whitelisted(path: str) -> bool:
    if path in WHITELIST_EXACT:
        return True
    return any(path.startswith(prefix) for prefix in WHITELIST_PREFIXES)


@dataclass(frozen=True)
class Violation:
    method: str
    path: str
    reason: str


@dataclass
class LintResult:
    routes_total: int = 0
    routes_protected: int = 0
    routes_whitelisted: int = 0
    violations: list[Violation] = field(default_factory=list)
    declared_codes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.violations


def _iter_apiroutes(routes, prefix: str = ""):
    """递归展开路由树，兼容两种 FastAPI：

    * 老版本 include_router 立即把子路由平铺进 app.routes；
    * 新版本用惰性 _IncludedRouter 包住子 APIRouter（original_router / include_context）。
    """
    for route in routes:
        if isinstance(route, APIRoute):
            path = route.path if route.path.startswith(prefix) else prefix + route.path
            yield route, path
            continue
        nested = getattr(route, "original_router", None)
        context = getattr(route, "include_context", None)
        nested_prefix = getattr(context, "prefix", "") or "" if context is not None else ""
        if nested is not None:
            yield from _iter_apiroutes(nested.routes, prefix + nested_prefix)
            continue
        sub_routes = getattr(route, "routes", None)
        if sub_routes:
            yield from _iter_apiroutes(sub_routes, prefix + nested_prefix)


def _iter_dependants(dependant):
    for sub in dependant.dependencies:
        yield sub
        yield from _iter_dependants(sub)


def collect_permission_codes(route: APIRoute) -> list[str]:
    """从路由依赖树里收集 require_permission 声明的 code（去重保序）。"""
    codes: list[str] = []
    for sub in _iter_dependants(route.dependant):
        code = getattr(sub.call, PERMISSION_ATTR, None)
        if code and code not in codes:
            codes.append(code)
    own = getattr(getattr(route, "endpoint", None), PERMISSION_ATTR, None)
    if own and own not in codes:
        codes.append(own)
    return codes


def lint_app(app: FastAPI) -> LintResult:
    result = LintResult()
    for route, path in _iter_apiroutes(app.routes):
        methods = sorted(m for m in route.methods if m not in {"HEAD", "OPTIONS"})
        if not methods:
            continue
        result.routes_total += 1
        declared = collect_permission_codes(route)
        result.declared_codes.extend(c for c in declared if c not in result.declared_codes)
        if is_whitelisted(path):
            result.routes_whitelisted += 1
            continue
        if not declared:
            for method in methods:
                result.violations.append(
                    Violation(method, path, "missing_permission_declaration")
                )
            continue
        result.routes_protected += 1
        for code in declared:
            if code not in PERMISSION_BY_CODE:
                for method in methods:
                    result.violations.append(
                        Violation(method, path, f"unknown_permission_code:{code}")
                    )
    result.violations.sort(key=lambda v: (v.path, v.method, v.reason))
    return result


def format_text(result: LintResult) -> str:
    lines = [
        "permission lint: routes={0} protected={1} whitelisted={2} violations={3}".format(
            result.routes_total,
            result.routes_protected,
            result.routes_whitelisted,
            len(result.violations),
        )
    ]
    for violation in result.violations:
        lines.append(f"  {violation.method} {violation.path}  [{violation.reason}]")
    lines.append("RESULT: " + ("OK" if result.ok else "FAIL"))
    return "\n".join(lines)


def format_json(result: LintResult) -> str:
    return json.dumps(
        {
            "ok": result.ok,
            "routes_total": result.routes_total,
            "routes_protected": result.routes_protected,
            "routes_whitelisted": result.routes_whitelisted,
            "declared_codes": result.declared_codes,
            "violations": [
                {"method": v.method, "path": v.path, "reason": v.reason}
                for v in result.violations
            ],
        },
        ensure_ascii=False,
        indent=2,
    )


def main(argv: list[str] | None = None, app: FastAPI | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.permissions.lint")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    if app is None:
        from app.main import build_app

        app = build_app()
    result = lint_app(app)
    print(format_json(result) if args.json else format_text(result))
    return 0 if result.ok else 1


if __name__ == "__main__":  # pragma: no cover - CLI 入口
    raise SystemExit(main())

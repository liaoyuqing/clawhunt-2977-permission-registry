"""FastAPI 应用装配 + 启动时权限注册表一致性校验。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import api_router
from app.config import get_settings
from app.db import get_engine, get_session_factory
from app.models import Base
from app.permissions.drift import check_registry_drift

logger = logging.getLogger("app.startup")


def _startup_registry_check() -> None:
    """建表（可选）+ 代码注册表与 DB 双向比对；DB 不可用只告警不阻断启动。"""
    settings = get_settings()
    try:
        if settings.auto_create_schema:
            Base.metadata.create_all(get_engine())
        session = get_session_factory()()
        try:
            report = check_registry_drift(session, auto_insert=settings.drift_auto_insert)
            session.commit()
        finally:
            session.close()
    except Exception as exc:  # pragma: no cover - 无数据库时的降级路径
        logger.warning("permission registry check skipped: %s", exc)
        return
    if not report.is_consistent:
        logger.warning(
            "permission registry drift detected: db_only=%s code_only=%s auto_inserted=%s",
            list(report.db_only),
            list(report.code_only),
            list(report.auto_inserted),
        )
    else:
        logger.info("permission registry consistent: %d rows", report.db_total)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _startup_registry_check()
    yield


def _register_undeclared_demo_route(app: FastAPI) -> None:
    """lint 自检钩子：故意注册一个未声明权限点的路由。

    仅当环境变量 PERMISSION_LINT_SELFTEST=1 时挂载，用于 AC2 与 CI 自检；
    生产部署不设置该变量即不存在这条路由。
    """

    @app.get("/api/demo/undeclared", tags=["demo"])
    def demo_undeclared() -> dict[str, bool]:
        return {"ok": True}


def build_app(*, extra_routes: bool | None = None) -> FastAPI:
    settings = get_settings()
    include_selftest = settings.lint_selftest if extra_routes is None else extra_routes

    app = FastAPI(
        title="会员空间平台 · 权限点注册表（示例服务）",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.include_router(api_router)

    @app.get("/healthz", tags=["ops"])
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    if include_selftest:
        _register_undeclared_demo_route(app)
    return app


app = build_app()

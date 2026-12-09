"""运营域路由：审计、系统配置、看板、AI、知识库、商机、线索。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.permissions.deps import require_permission

router = APIRouter(tags=["ops"])


@router.get("/api/audit/logs", dependencies=[Depends(require_permission("audit.log.read"))])
def list_audit_logs() -> dict[str, object]:
    return {"items": []}


@router.put("/api/sys/config", dependencies=[Depends(require_permission("sys.config.manage"))])
def update_sys_config(payload: dict[str, object]) -> dict[str, object]:
    """sensitive：系统配置，需 step-up。"""
    return {"updated": payload}


@router.get("/api/dash/exec/overview", dependencies=[Depends(require_permission("dash.exec.read"))])
def exec_overview() -> dict[str, object]:
    return {"members": 0, "opportunities": 0}


@router.post("/api/ai/assistant/ask", dependencies=[Depends(require_permission("ai.assistant.use"))])
def ask_assistant(payload: dict[str, object]) -> dict[str, object]:
    return {"answer": "mock", "payload": payload}


@router.get("/api/kb/articles", dependencies=[Depends(require_permission("kb.article.read"))])
def list_articles() -> dict[str, object]:
    return {"items": []}


@router.post("/api/kb/articles", dependencies=[Depends(require_permission("kb.article.write"))])
def create_article(payload: dict[str, object]) -> dict[str, object]:
    return {"created": True, "article": payload}


@router.post(
    "/api/kb/articles/{article_id}/publish",
    dependencies=[Depends(require_permission("kb.article.publish"))],
)
def publish_article(article_id: str) -> dict[str, object]:
    return {"article_id": article_id, "published": True}


@router.get("/api/opp/demands", dependencies=[Depends(require_permission("opp.demand.read"))])
def list_demands() -> dict[str, object]:
    return {"items": []}


@router.post("/api/lead/prospects", dependencies=[Depends(require_permission("lead.prospect.write"))])
def create_prospect(payload: dict[str, object]) -> dict[str, object]:
    return {"created": True, "prospect": payload}


@router.get("/api/dash/site/overview", dependencies=[Depends(require_permission("dash.site.read"))])
def site_overview() -> dict[str, object]:
    return {"visitors": 0}

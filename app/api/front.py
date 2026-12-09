"""前台/访客相关路由（全部显式声明权限点）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.permissions.deps import require_permission
from app.security.principal import Principal

router = APIRouter(prefix="/api/front", tags=["front"])


@router.get("/visitors", dependencies=[Depends(require_permission("front.visitor.read"))])
def list_visitors(limit: int = 20) -> dict[str, object]:
    """访客登记列表（示例桩数据）。"""
    return {"items": [], "limit": limit}


@router.post("/visitors", dependencies=[Depends(require_permission("front.visitor.write"))])
def create_visitor(payload: dict[str, object]) -> dict[str, object]:
    return {"created": True, "visitor": payload}


@router.post("/checkin", dependencies=[Depends(require_permission("front.checkin.write"))])
def create_checkin(payload: dict[str, object]) -> dict[str, object]:
    return {"checked_in": True, "checkin": payload}


@router.get("/whoami")
def whoami(principal: Principal = Depends(require_permission("front.visitor.read"))) -> dict[str, object]:
    """演示：依赖注入的调用主体可直接用于业务判断。"""
    return {"user_id": principal.user_id, "step_up": principal.step_up}

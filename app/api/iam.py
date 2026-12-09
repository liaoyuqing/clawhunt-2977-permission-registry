"""身份路由：auth 子路由在白名单内（无主体可校验），其余均需声明。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.permissions.deps import require_permission

router = APIRouter(prefix="/api/iam", tags=["iam"])
auth_router = APIRouter(prefix="/api/iam/auth", tags=["iam-auth"])


@auth_router.post("/login")
def login(payload: dict[str, object]) -> dict[str, object]:
    """白名单：登录前没有主体，无法声明权限点。"""
    return {"access_token": "demo-token", "token_type": "bearer"}


@auth_router.post("/refresh")
def refresh(payload: dict[str, object]) -> dict[str, object]:
    return {"access_token": "demo-token", "token_type": "bearer"}


@auth_router.post("/logout")
def logout(payload: dict[str, object]) -> dict[str, object]:
    return {"revoked": True}


@router.get("/users", dependencies=[Depends(require_permission("iam.user.read"))])
def list_users() -> dict[str, object]:
    return {"items": []}


@router.post("/users", dependencies=[Depends(require_permission("iam.user.manage"))])
def create_user(payload: dict[str, object]) -> dict[str, object]:
    return {"created": True, "user": payload}


@router.post(
    "/roles/assign",
    dependencies=[Depends(require_permission("iam.role.assign"))],
)
def assign_role(payload: dict[str, object]) -> dict[str, object]:
    """sensitive：角色分配，需 step-up。"""
    return {"assigned": True, "payload": payload}

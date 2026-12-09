"""业务路由聚合；lint 扫描的入口就是这个 APIRouter 挂到 app 上的全部路由。"""

from fastapi import APIRouter

from app.api import crm, front, iam, ops, space

api_router = APIRouter()
api_router.include_router(front.router)
api_router.include_router(space.router)
api_router.include_router(crm.router)
api_router.include_router(iam.router)
api_router.include_router(iam.auth_router)
api_router.include_router(ops.router)

__all__ = ["api_router"]

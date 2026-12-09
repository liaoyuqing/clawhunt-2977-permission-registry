"""路由权限声明依赖：require_permission("域.对象.动作")。

声明即校验：
  * 调用方未持有该权限点 -> 403 permission_denied；
  * 权限点在注册表中标记 sensitive，且请求未带 step-up 标志 -> 403 step_up_required。

lint（app/permissions/lint.py）通过依赖上的 __permission_code__ 属性识别声明，
因此受保护路由必须显式写 Depends(require_permission(...))，不能只写在文档里。
"""
from __future__ import annotations

from typing import Any, Callable, Coroutine

from fastapi import Depends, HTTPException, status

from app.permissions.registry import PERMISSION_BY_CODE
from app.security.principal import Principal, get_principal

#: lint 识别权限声明的属性名。
PERMISSION_ATTR = "__permission_code__"


def require_permission(code: str) -> Callable[..., Coroutine[Any, Any, Principal]]:
    """返回一个 FastAPI 依赖；code 必须存在于代码注册表。"""
    if code not in PERMISSION_BY_CODE:
        raise RuntimeError(
            f"require_permission({code!r}): code is not declared in app.permissions.registry"
        )
    sensitive = PERMISSION_BY_CODE[code].sensitive

    async def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if not principal.has(code):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "permission_denied", "permission": code},
            )
        if sensitive and not principal.step_up:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "step_up_required", "permission": code},
            )
        return principal

    setattr(dependency, PERMISSION_ATTR, code)
    setattr(dependency, "__permission_sensitive__", sensitive)
    dependency.__name__ = "require_permission_" + code.replace(".", "_")
    dependency.__doc__ = f"Require permission {code}"
    return dependency

"""权限点子系统：注册表、种子、一致性校验、依赖与路由检查。"""

from app.permissions.registry import (
    PERMISSION_BY_CODE,
    PERMISSION_CODES,
    PERMISSIONS,
    SENSITIVE_CODES,
    PermissionDef,
)

__all__ = [
    "PERMISSION_BY_CODE",
    "PERMISSION_CODES",
    "PERMISSIONS",
    "SENSITIVE_CODES",
    "PermissionDef",
]

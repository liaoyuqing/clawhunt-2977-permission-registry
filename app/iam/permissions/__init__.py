"""兼容入口：需求原文 CLI 路径为 python -m app.iam.permissions lint。

实现仍在 app/permissions/*，此处只做转发，避免两份事实源。
"""

from app.permissions.registry import PERMISSION_BY_CODE, PERMISSIONS, SENSITIVE_CODES

__all__ = ["PERMISSION_BY_CODE", "PERMISSIONS", "SENSITIVE_CODES"]

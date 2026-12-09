"""最小鉴权桩：从请求头解析调用主体。

这是本单明确的 mock 点：真实部署由网关校验 JWT 并注入 claims，本模块只负责
把「用户 + 已授予权限点 + step-up 标志」变成 Principal，便于单测断言 403 与 step-up。
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

MOCK_USER_HEADER = "X-Mock-User"
MOCK_PERMISSIONS_HEADER = "X-Mock-Permissions"
MOCK_STEP_UP_HEADER = "X-Mock-Step-Up"


@dataclass(frozen=True, slots=True)
class Principal:
    user_id: str
    permissions: frozenset[str]
    step_up: bool = False

    def has(self, code: str) -> bool:
        return code in self.permissions


def parse_principal(headers) -> Principal:
    """headers 为 Starlette Headers 或普通 dict（大小写不敏感由调用方保证）。"""
    raw_user = headers.get(MOCK_USER_HEADER) or "anonymous"
    raw_perms = headers.get(MOCK_PERMISSIONS_HEADER) or ""
    raw_step_up = (headers.get(MOCK_STEP_UP_HEADER) or "").strip().lower()
    permissions = frozenset(
        part.strip() for part in raw_perms.split(",") if part.strip()
    )
    return Principal(
        user_id=raw_user.strip() or "anonymous",
        permissions=permissions,
        step_up=raw_step_up in {"1", "true", "yes"},
    )


def get_principal(request: Request) -> Principal:
    return parse_principal(request.headers)

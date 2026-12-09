"""会员 CRM 路由：含敏感读取与导出（sensitive=True，要求 step-up）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.permissions.deps import require_permission

router = APIRouter(prefix="/api/crm", tags=["crm"])


@router.get("/members", dependencies=[Depends(require_permission("crm.member.read_basic"))])
def list_members() -> dict[str, object]:
    return {"items": [], "fields": "basic"}


@router.get(
    "/members/{member_id}/profile",
    dependencies=[Depends(require_permission("crm.member.read"))],
)
def get_member_profile(member_id: str) -> dict[str, object]:
    return {"member_id": member_id, "profile": {}}


@router.get(
    "/members/export",
    dependencies=[Depends(require_permission("crm.export"))],
)
def export_members() -> dict[str, object]:
    """sensitive 权限点：未带 step-up 标志时由依赖层返回 403。"""
    return {"export_url": "https://example.invalid/exports/demo.csv"}


@router.get(
    "/contacts/{contact_id}",
    dependencies=[Depends(require_permission("crm.contact.read_sensitive"))],
)
def get_contact_sensitive(contact_id: str) -> dict[str, object]:
    return {"contact_id": contact_id, "mobile": "13800000000"}


@router.post(
    "/members/{member_id}/followups",
    dependencies=[Depends(require_permission("crm.followup.write"))],
)
def create_followup(member_id: str, payload: dict[str, object]) -> dict[str, object]:
    return {"member_id": member_id, "followup": payload}

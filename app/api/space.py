"""场地与预约路由。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.permissions.deps import require_permission

router = APIRouter(prefix="/api/space", tags=["space"])


@router.get("/bookings", dependencies=[Depends(require_permission("space.booking.read"))])
def list_bookings() -> dict[str, object]:
    return {"items": []}


@router.post("/bookings", dependencies=[Depends(require_permission("space.booking.write"))])
def create_booking(payload: dict[str, object]) -> dict[str, object]:
    return {"created": True, "booking": payload}


@router.put("/resources/{resource_id}", dependencies=[Depends(require_permission("space.resource.manage"))])
def update_resource(resource_id: str, payload: dict[str, object]) -> dict[str, object]:
    return {"resource_id": resource_id, "updated": payload}

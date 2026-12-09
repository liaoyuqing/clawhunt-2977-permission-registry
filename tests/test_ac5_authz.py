"""附加：require_permission 对无权限用户 403，敏感权限点要求 step-up 标志。"""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.main import build_app


def make_client() -> TestClient:
    """不进入 lifespan：只想验证依赖层，不触碰数据库。"""
    return TestClient(build_app(extra_routes=False))


def test_forbidden_without_permission() -> None:
    response = make_client().get("/api/crm/members")
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "permission_denied"


def test_allowed_with_permission() -> None:
    response = make_client().get(
        "/api/crm/members", headers={"X-Mock-Permissions": "crm.member.read_basic"}
    )
    assert response.status_code == 200


def test_sensitive_requires_step_up() -> None:
    client = make_client()
    headers = {"X-Mock-Permissions": "crm.export"}
    denied = client.get("/api/crm/members/export", headers=headers)
    assert denied.status_code == 403
    assert denied.json()["detail"]["code"] == "step_up_required"

    allowed = client.get(
        "/api/crm/members/export",
        headers={**headers, "X-Mock-Step-Up": "1"},
    )
    assert allowed.status_code == 200

    print(
        "ac5 machine: "
        + json.dumps(
            {
                "no_permission": 403,
                "sensitive_without_stepup": 403,
                "sensitive_with_stepup": 200,
                "healthz": client.get("/healthz").status_code,
            },
            ensure_ascii=False,
        )
    )


def test_role_assign_is_sensitive_too() -> None:
    client = make_client()
    headers = {"X-Mock-Permissions": "iam.role.assign"}
    assert client.post("/api/iam/roles/assign", json={}, headers=headers).status_code == 403
    allowed = client.post(
        "/api/iam/roles/assign", json={}, headers={**headers, "X-Mock-Step-Up": "1"}
    )
    assert allowed.status_code == 200

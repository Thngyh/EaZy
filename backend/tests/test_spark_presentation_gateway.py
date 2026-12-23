import httpx
import pytest
from backend.tools.spark_presentation_gateway import PROJECT, create_gateway
from fastapi.testclient import TestClient

ORIGIN = "https://example-presentation.trycloudflare.com"
OWNER = {"Authorization": "Bearer owner"}
TENANT = {"Authorization": "Bearer tenant"}


@pytest.fixture
def gateway(tmp_path):
    (tmp_path / "index.html").write_text("Presentation Web", encoding="utf-8")
    calls = []

    def verify(token):
        if token == "forged":
            raise ValueError("Bad signature")
        return {
            "sub": {"owner": "presentation-owner", "tenant": "presentation-tenant"}.get(
                token, "outside-staging-account"
            ),
            "iss": "https://securetoken.google.com/" + PROJECT,
            "aud": PROJECT,
            "email_verified": True,
            "eazy_role": "TENANT" if token == "tenant" else "OWNER",
        }

    def upstream(request):
        calls.append(request)
        if request.url.path.endswith("/join-codes"):
            return httpx.Response(201, json={"code": "synthetic-code"})
        return httpx.Response(200, json={"status": "ok"})

    app = create_gateway(
        tmp_path,
        ORIGIN,
        {"presentation-owner": "OWNER", "presentation-tenant": "TENANT"},
        True,
        verifier=verify,
        transport=httpx.MockTransport(upstream),
    )
    with TestClient(app, base_url=ORIGIN) as client:
        yield client, calls


def test_gateway_serves_web_but_only_proxies_authorized_accounts(gateway):
    client, calls = gateway
    assert client.get("/").text == "Presentation Web"
    assert client.get("/api/v1/health").status_code == 200
    assert len(calls) == 1
    for headers, code in [
        ({}, 401),
        ({"Authorization": "Bearer forged"}, 401),
        ({"Authorization": "Bearer outside"}, 403),
    ]:
        assert client.get("/api/v1/properties", headers=headers).status_code == code
    assert len(calls) == 1
    response = client.get("/api/v1/properties?limit=10", headers=OWNER)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert str(calls[-1].url) == "https://127.0.0.1:18443/api/v1/properties?limit=10"
    assert calls[-1].headers["Authorization"] == "Bearer owner"


def test_gateway_never_forwards_admin_registration_or_other_origins(gateway):
    client, calls = gateway
    for path in (
        "admin/topup-requests",
        "account/onboarding",
        "account/registration-draft",
        "notifications/push-device",
        "internal/health",
    ):
        assert client.post("/api/v1/" + path, headers=OWNER, json={}).status_code == 404
    assert (
        client.get(
            "/api/v1/properties", headers={**OWNER, "Origin": "https://foreign.test"}
        ).status_code
        == 403
    )
    assert client.get("/", headers={"Host": "foreign.test"}).status_code == 421
    assert calls == []


def test_tenant_can_join_only_invites_emitted_by_the_presentation(gateway):
    client, calls = gateway
    assert (
        client.post(
            "/api/v1/join-requests", headers=TENANT, json={"code": "foreign-code"}
        ).status_code
        == 403
    )
    assert calls == []
    assert (
        client.post("/api/v1/properties/example/join-codes", headers=OWNER, json={}).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/join-requests", headers=TENANT, json={"code": "synthetic-code"}
        ).status_code
        == 200
    )
    assert len(calls) == 2

"""Staging ASGI contracts with injected doubles; no live cloud resources."""

from copy import deepcopy
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest
from cloud_support import clean_cloud_environment, runtime_double, staging
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository
from telemetry_support import MemoryProjection, Rig

from eazy.domain import AppError
from eazy.main import create_app
from eazy.pricing.service import FINANCIAL_COLLECTIONS, PricingService
from eazy.wallets.service import WalletService


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    clean_cloud_environment(monkeypatch)


@pytest.fixture
def client():
    repository = MemoryRepository()
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            staging(),
            verifier=identity,
            identities=identity,
            management_repository=repository,
            telemetry_projection=MemoryProjection(),
        )
    ) as test_client:
        yield test_client, repository


def test_staging_health_auth_and_exact_cors(client):
    api, _ = client
    health = api.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json() == {
        "status": "ok",
        "environment": "staging",
        "firebase_mode": "cloud",
        "project_id": staging().project_id,
    }
    assert api.get("/api/v1/me").status_code == 401
    assert api.get("/api/v1/me", headers={"Authorization": "Bearer owner-a"}).json() == {
        "uid": "owner-a",
        "role": "OWNER",
    }
    headers = {"Origin": "https://staging.example.test", "Access-Control-Request-Method": "POST"}
    assert api.options("/api/v1/auth/verify", headers=headers).status_code == 200
    headers["Origin"] = "http://localhost:8080"
    assert api.options("/api/v1/auth/verify", headers=headers).status_code == 400
    assert api.post("/api/v1/device/telemetry", json={}).status_code == 404


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "/wallets/personal", None),
        ("GET", "/wallets/home", None),
        ("GET", "/wallets/topup-requests", None),
        ("GET", "/wallets/" + "a" * 32, None),
        ("GET", "/wallets/" + "a" * 32 + "/transactions", None),
        ("GET", "/financial/receipts/" + "a" * 32, None),
        ("GET", "/admin/topup-requests", None),
        (
            "POST",
            "/wallets/transfers",
            {
                "destination_wallet_id": "a" * 32,
                "amount": "10.00",
                "idempotency_key": "contract-operation-001",
            },
        ),
        (
            "POST",
            "/wallets/topup-requests",
            {
                "destination_wallet_id": "a" * 32,
                "amount": "10.00",
                "idempotency_key": "contract-operation-001",
            },
        ),
        (
            "POST",
            "/wallets/" + "a" * 32 + "/adjustments",
            {
                "direction": "credit",
                "amount": "10.00",
                "reason": "Contract",
                "idempotency_key": "contract-operation-001",
            },
        ),
        (
            "POST",
            "/admin/topup-requests/" + "a" * 32 + "/approve",
            {"idempotency_key": "contract-operation-001"},
        ),
        (
            "POST",
            "/admin/topup-requests/" + "a" * 32 + "/reject",
            {"idempotency_key": "contract-operation-001"},
        ),
    ],
)
def test_staging_finance_fails_before_any_repository_or_wallet_work(
    client,
    monkeypatch,
    method,
    path,
    body,
):
    api, repository = client
    for collection in FINANCIAL_COLLECTIONS:
        repository.records[collection, "retained"] = {"id": "retained", "marker": "unchanged"}
    before = deepcopy(repository.records)
    run = Mock(side_effect=AssertionError("Finance must not touch the repository"))
    ensure = Mock(side_effect=AssertionError("Finance must not discover wallets"))
    monkeypatch.setattr(repository, "run", run)
    monkeypatch.setattr(WalletService, "ensure", ensure)
    response = api.request(
        method, "/api/v1" + path, json=body, headers={"Authorization": "Bearer owner-a"}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "SIMULATION_DISABLED"
    run.assert_not_called()
    ensure.assert_not_called()
    assert repository.records == before


def test_staging_preview_stays_non_posting_and_missing_cost_is_not_zero():
    repo = MemoryRepository()
    projection = MemoryProjection()
    rig = Rig(repo, projection, at=datetime(2026, 11, 1, tzinfo=UTC))
    rig.accept(rig.row())
    rig.accept(rig.row(1, "101"))
    PricingService(repo, clock=lambda: datetime(2026, 10, 1, tzinfo=UTC)).configure(
        rig.owner,
        rig.point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "effective_month": "2026-11",
            "rate_rm_per_kwh": "0.50",
            "expected_version": 0,
        },
    )
    before = deepcopy(repo.records)
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            staging(),
            verifier=identity,
            identities=identity,
            management_repository=repo,
            telemetry_projection=projection,
        )
    ) as api:
        path = "/api/v1/monitoring-points/" + rig.point["id"] + "/billing/preview"
        headers = {"Authorization": "Bearer owner-a"}
        for _ in range(2):
            response = api.get(path, params={"period": "2026-11"}, headers=headers)
            assert response.status_code == 200
            assert response.json()["non_posting"] is True
            assert response.json()["rounded_preview_sen"] == 50
        missing = api.get(path, params={"period": "2026-12"}, headers=headers)
        assert missing.status_code == 200 and missing.json()["rounded_preview_sen"] is None
        assert api.get(path, headers={"Authorization": "Bearer tenant-a"}).status_code == 404
    assert repo.records == before


def test_composition_selects_only_cloud_defaults_and_cleans_up_partial_startup(monkeypatch):
    runtime, _, _ = runtime_double(monkeypatch)
    identity = FixtureIdentity()
    identity.close = Mock()
    repository = MemoryRepository()
    repository.close = Mock()
    projection = MemoryProjection()
    runtime_constructor = Mock(return_value=runtime)
    identity_constructor = Mock(return_value=identity)
    repository_constructor = Mock(return_value=repository)
    projection_constructor = Mock(return_value=projection)
    # This composition test has no real Auth SDK: explicitly double the newly
    # composed read-only boundaries, preserving all original HTTP assertions.
    token_constructor = Mock(return_value=identity)
    role_constructor = Mock(return_value=identity)
    monkeypatch.setattr("eazy.main.FirebaseAccountTokenVerifier", token_constructor)
    monkeypatch.setattr("eazy.main.VerifiedAccountRoles", role_constructor)
    for name, constructor in (
        ("CloudRuntime", runtime_constructor),
        ("CloudIdentityAdapter", identity_constructor),
        ("CloudFirestoreRepository", repository_constructor),
        ("CloudRtdbProjection", projection_constructor),
    ):
        monkeypatch.setattr("eazy.main." + name, constructor)
    for name in ("FirebaseIdentityAdapter", "FirestoreManagementRepository", "RtdbProjection"):
        monkeypatch.setattr(
            "eazy.main." + name, Mock(side_effect=AssertionError("No Local fallback"))
        )
    with TestClient(create_app(staging())) as api:
        assert api.get("/api/v1/health").json()["firebase_mode"] == "cloud"
        assert (
            api.get("/api/v1/me", headers={"Authorization": "Bearer tenant-a"}).status_code == 200
        )
    for constructor in (
        runtime_constructor,
        identity_constructor,
        repository_constructor,
        projection_constructor,
    ):
        assert constructor.call_count == 1
    assert identity.close.call_count == repository.close.call_count == 1
    token_constructor.assert_called_once_with(identity)
    role_constructor.assert_called_once()
    projection_constructor.side_effect = AppError("PROJECTION_UNAVAILABLE", "Contract", 503)
    with pytest.raises(AppError):
        with TestClient(create_app(staging())):
            pass
    assert identity.close.call_count == repository.close.call_count == 2


def test_configuration_is_rechecked_before_startup_after_app_creation(monkeypatch):
    identity = FixtureIdentity()
    app = create_app(
        staging(),
        verifier=identity,
        identities=identity,
        management_repository=MemoryRepository(),
        telemetry_projection=MemoryProjection(),
    )
    monkeypatch.setenv("FIREBASE_STORAGE_EMULATOR_HOST", "127.0.0.1:9199")
    with pytest.raises(ValueError):
        with TestClient(app):
            pass

"""Gated HTTP composition, strict empty requests and existing auth boundaries."""

from datetime import timedelta

import pytest
from analysis_support import NOW, seed_history
from cloud_support import clean_cloud_environment, staging
from fastapi import Request
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository
from telemetry_support import MemoryProjection, Rig

from eazy.analysis.api import service
from eazy.analysis.service import AnalysisService
from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.main import create_app

OWNER = {"Authorization": "Bearer owner-a"}
TENANT = {"Authorization": "Bearer tenant-a"}


@pytest.fixture
def api(monkeypatch):
    clean_cloud_environment(monkeypatch)
    rig = Rig(MemoryRepository(), MemoryProjection(), at=NOW - timedelta(days=100))
    seed_history(rig.repo, rig.point)
    identity = FixtureIdentity()
    app = create_app(
        Settings(_env_file=None, EAZY_ENV="test", EAZY_ANALYSIS_ENABLED=True),
        verifier=identity,
        identities=identity,
        management_repository=rig.repo,
        telemetry_projection=rig.projection,
    )

    def frozen(request: Request):
        checked = service(request)
        return AnalysisService(checked.repository, lambda: NOW)

    app.dependency_overrides[service] = frozen
    with TestClient(app) as client:
        yield client, rig, "/api/v1/monitoring-points/" + rig.point["id"] + "/analysis"


def test_real_http_contract_keeps_advisory_and_non_posting_flags_and_has_current_scope(api):
    client, rig, base = api
    assert client.get("/api/v1/analysis/capabilities", headers=OWNER).json()["enabled"] is True
    response = client.get(base, headers=OWNER)
    assert response.status_code == 200
    assert response.json()["prediction"]["selected_method"]
    assert response.json()["advisory_only"] is True and response.json()["non_posting"] is True
    assert client.get(base).status_code == 401
    assert client.get(base, headers=TENANT).status_code == 404
    assert client.get(base, headers={"Authorization": "Bearer owner-b"}).status_code == 404
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 24)
    join = rig.management.submit_join(Principal("tenant-a", Role.TENANT), invite["code"])
    lease = rig.management.decide_join(rig.owner, join["id"], True, [], [rig.point["id"]])
    assert client.get(base + "/access", headers=TENANT).json() == {"authorized": True}
    assert client.post(base + "/evaluate", headers=TENANT, json={}).status_code == 200
    rig.management.end_tenancy(rig.owner, lease["id"], 1, "Synthetic revocation")
    for suffix in ("", "/access", "/history"):
        assert client.get(base + suffix, headers=TENANT).status_code == 404
    assert client.post(base + "/evaluate", headers=TENANT, json={}).status_code == 404
    assert client.get("/api/v1/me", headers=TENANT).status_code == 200


@pytest.mark.parametrize(
    "body", [{"values": [999]}, {"owner_uid": "owner-a"}, {"post_money": True}]
)
def test_evaluation_does_not_accept_client_history_roles_model_weights_or_authority(api, body):
    client, _, base = api
    assert client.post(base + "/evaluate", headers=OWNER, json=body).status_code == 422


@pytest.mark.parametrize("query", ["limit=0", "limit=51", "cursor=../../../secrets"])
def test_history_request_bounds(api, query):
    client, _, base = api
    assert client.get(base + "/history?" + query, headers=OWNER).status_code == 422


def test_default_off_copied_invalid_profile_and_staging_cannot_run_analysis(api, monkeypatch):
    client, _, base = api
    config = client.app.state.settings
    client.app.state.settings = config.model_copy(update={"analysis_enabled": False})
    assert client.get(base, headers=OWNER).status_code == 409
    assert client.get("/api/v1/analysis/capabilities", headers=OWNER).json()["enabled"] is False
    for change in [
        {"project_id": "demo-other"},
        {"use_emulators": False},
        {"environment": "staging"},
        {"analysis_enabled": "true"},
    ]:
        client.app.state.settings = config.model_copy(update=change)
        assert client.get(base, headers=OWNER).status_code == 409
    clean_cloud_environment(monkeypatch)
    with pytest.raises(ValueError):
        create_app(staging().model_copy(update={"analysis_enabled": True}))

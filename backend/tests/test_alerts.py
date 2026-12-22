"""Rule detection scope, quality, boundedness, replay and financial isolation."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository
from pydantic import ValidationError
from telemetry_support import MemoryProjection, Rig

from eazy.alerts.models import ConfigureRules
from eazy.alerts.service import AlertService
from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.main import create_app


def policy(*kinds, **changes):
    return ConfigureRules.model_validate(
        {
            "expected_version": 0,
            "rules": [
                {
                    "kind": kind,
                    "threshold": "120" if kind == "STALE_REPORTING" else "300",
                    "duration_seconds": 30,
                    "cooldown_seconds": 30,
                    **changes,
                }
                for kind in kinds
            ],
        }
    )


@pytest.fixture
def setup():
    rig = Rig(MemoryRepository(), MemoryProjection())
    service = AlertService(rig.repo, lambda: rig.at)
    return rig, service


def test_all_four_rules_and_stale_is_connectivity_not_consumption(setup):
    rig, s = setup
    s.configure(
        rig.owner,
        rig.point["id"],
        policy("HIGH_POWER", "POWER_INCREASE", "SUSTAINED_HIGH", "STALE_REPORTING"),
    )
    for sequence in range(4):
        rig.accept(rig.row(sequence, str(100 + sequence), power_w="360"))
    events = s.evaluate(rig.owner, rig.point["id"])["created"]
    assert {e["rule"] for e in events} == {"HIGH_POWER", "SUSTAINED_HIGH"}
    rig.accept(rig.row(4, "105", power_w="720", current_a="3"))
    assert {e["rule"] for e in s.evaluate(rig.owner, rig.point["id"])["created"]} == {
        "POWER_INCREASE"
    }
    rig.at += timedelta(seconds=121)
    events = s.evaluate(rig.owner, rig.point["id"])["created"]
    assert len(events) == 1 and events[0]["rule"] == "STALE_REPORTING"
    assert events[0]["category"] == "CONNECTIVITY"
    assert events[0]["unit"] == "seconds" and events[0]["quality"] == "MISSING_OR_STALE"
    assert s.evaluate(rig.owner, rig.point["id"])["created"] == []


def test_missing_is_not_zero_and_no_binding_has_no_false_loss_event(setup):
    rig, s = setup
    s.configure(rig.owner, rig.point["id"], policy("STALE_REPORTING", "HIGH_POWER"))
    rig.at += timedelta(seconds=121)
    result = s.evaluate(rig.owner, rig.point["id"])
    assert result["evidence_status"] == "MISSING_OR_STALE"
    assert result["created"][0]["reading_id"] is None
    assert result["created"][0]["observed_value"] == "121"
    rig.management.bind_device(rig.owner, rig.point["id"], None, rig.point["version"])
    assert s.evaluate(rig.owner, rig.point["id"])["evidence_status"] == "NO_ACTIVE_BINDING"


def test_zero_power_does_not_alert_or_mean_off(setup):
    rig, s = setup
    s.configure(
        rig.owner, rig.point["id"], policy("HIGH_POWER", "POWER_INCREASE", "SUSTAINED_HIGH")
    )
    rig.accept(rig.row(power_w="0", current_a="0"))
    assert s.evaluate(rig.owner, rig.point["id"])["created"] == []
    assert rig.telemetry.live(rig.owner, rig.point["id"])["latest"]["power_w"] == "0"


@pytest.mark.parametrize("scenario", ["gap", "quarantine", "rejected", "replacement"])
def test_quality_and_binding_boundaries_never_prove_sustained_or_increase(setup, scenario):
    rig, s = setup
    s.configure(rig.owner, rig.point["id"], policy("SUSTAINED_HIGH", "POWER_INCREASE"))
    rig.accept(rig.row())
    if scenario == "gap":
        rig.accept(rig.row(8, "100.01", seconds=40, power_w="720", current_a="3"))
    elif scenario == "quarantine":
        assert rig.accept(rig.row(1, "0"))["quality"] == "QUARANTINED"
    elif scenario == "rejected":
        assert rig.accept(rig.row(1, "100.01", power_w="720"))["quality"] == "REJECTED"
    else:
        device = rig.management.provision_local_device(rig.owner, "replacement", "x")
        rig.point = rig.management.bind_device(rig.owner, rig.point["id"], device["id"], 2)
    assert s.evaluate(rig.owner, rig.point["id"])["created"] == []


def test_cooldown_replay_concurrency_and_immutable_history(setup):
    rig, s = setup
    s.configure(rig.owner, rig.point["id"], policy("HIGH_POWER"))
    rig.accept(rig.row())
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: s.evaluate(rig.owner, rig.point["id"]), range(4)))
    assert sum(len(r["created"]) for r in results) == 1
    old = deepcopy(rig.records("alertEvents"))
    original_rules = deepcopy(rig.records("alertRuleVersions"))
    rig.accept(rig.row(1, "100.01"))
    assert s.evaluate(rig.owner, rig.point["id"])["created"] == []
    rig.accept(rig.row(2, "100.02", seconds=30))
    assert len(s.evaluate(rig.owner, rig.point["id"])["created"]) == 1
    new = policy("HIGH_POWER", threshold="400")
    new.expected_version = 1
    s.configure(rig.owner, rig.point["id"], new)
    assert s.evaluate(rig.owner, rig.point["id"])["created"] == []
    assert all(row in rig.records("alertEvents") for row in old)
    assert all(row in rig.records("alertRuleVersions") for row in original_rules)
    assert len(s.history(rig.owner, rig.point["id"], 1, None)["items"]) == 1
    page = s.history(rig.owner, rig.point["id"], 1, None)
    assert page["next_cursor"]
    second = s.history(rig.owner, rig.point["id"], 1, page["next_cursor"])
    assert second["items"][0]["id"] != page["items"][0]["id"]


def test_current_scope_and_cas_and_financial_collections_preserved(setup):
    rig, s = setup
    tenant = Principal("tenant-a", Role.TENANT)
    other = Principal("owner-b", Role.OWNER)
    for actor in (tenant, other):
        for operation in (
            lambda actor=actor: s.rules(actor, rig.point["id"]),
            lambda actor=actor: s.history(actor, rig.point["id"], 20, None),
            lambda actor=actor: s.evaluate(actor, rig.point["id"]),
        ):
            with pytest.raises(AppError, match="NOT_FOUND"):
                operation()
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 1)
    request = rig.management.submit_join(tenant, invite["code"])
    tenancy = rig.management.decide_join(rig.owner, request["id"], True, [], [rig.point["id"]])
    with pytest.raises(AppError, match="FORBIDDEN"):
        s.configure(tenant, rig.point["id"], policy("HIGH_POWER"))
    s.configure(rig.owner, rig.point["id"], policy("HIGH_POWER"))
    with pytest.raises(AppError, match="STALE_VERSION"):
        s.configure(rig.owner, rig.point["id"], policy("HIGH_POWER"))
    rig.accept(rig.row())
    before = deepcopy(
        {
            k: v
            for k, v in rig.repo.records.items()
            if k[0] != "alertEvents" and k[0] != "alertEvaluationState"
        }
    )
    assert len(s.evaluate(tenant, rig.point["id"])["created"]) == 1
    assert before == {
        k: v
        for k, v in rig.repo.records.items()
        if k[0] != "alertEvents" and k[0] != "alertEvaluationState"
    }
    rig.management.end_tenancy(rig.owner, tenancy["id"], 1, "revoked")
    for operation in (
        lambda: s.rules(tenant, rig.point["id"]),
        lambda: s.history(tenant, rig.point["id"], 20, None),
        lambda: s.evaluate(tenant, rig.point["id"]),
    ):
        with pytest.raises(AppError, match="NOT_FOUND"):
            operation()


@pytest.mark.parametrize(
    "change",
    [
        {"threshold": "NaN"},
        {"threshold": "-1"},
        {"threshold": "0"},
        {"threshold": 100},
        {"threshold": "1e3"},
        {"threshold": "60001"},
        {"threshold": "1.0000000001"},
        {"duration_seconds": 0},
        {"duration_seconds": 3601},
        {"duration_seconds": True},
        {"cooldown_seconds": 29},
        {"cooldown_seconds": 86401},
        {"enabled": "true"},
        {"kind": "AI"},
        {"unexpected": "injection"},
    ],
)
def test_malicious_and_unbounded_rules_rejected(change):
    with pytest.raises(ValidationError):
        policy("HIGH_POWER", **change)


def test_duplicate_stale_threshold_and_version_validation():
    for payload in (
        {"expected_version": 0, "rules": [{"kind": "STALE_REPORTING", "threshold": "29"}]},
        {"expected_version": True, "rules": []},
        {"expected_version": 0, "rules": [{"kind": "HIGH_POWER", "threshold": "100"}] * 2},
        {"expected_version": 0, "rules": [], "uid": "owner-b"},
    ):
        with pytest.raises(ValidationError):
            ConfigureRules.model_validate(payload)


def test_api_auth_limits_evaluation_and_no_public_ingress(setup):
    rig, s = setup
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            Settings(_env_file=None, EAZY_ENV="test"),
            verifier=identity,
            identities=identity,
            management_repository=rig.repo,
            telemetry_projection=rig.projection,
        )
    ) as client:
        path = f"/api/v1/monitoring-points/{rig.point['id']}"
        assert client.get(path + "/alerts").status_code == 401
        owner = {"Authorization": "Bearer owner-a"}
        assert (
            client.patch(
                path + "/alert-rules",
                headers=owner,
                json=policy("HIGH_POWER").model_dump(mode="json"),
            ).status_code
            == 200
        )
        assert client.get(path + "/alerts", headers=owner, params={"limit": 51}).status_code == 422
        assert (
            client.post(
                path + "/alerts/evaluate", headers=owner, json={"uid": "owner-b"}
            ).status_code
            == 422
        )
        rig.accept(rig.row())
        # Real wall clock sees fixture as stale: no false consumption event.
        result = client.post(path + "/alerts/evaluate", headers=owner, json={})
        assert result.status_code == 200 and result.json()["created"] == []
        assert client.post("/api/v1/device/telemetry", headers=owner, json={}).status_code == 404


def test_sustained_sample_budget_is_explicit_and_never_invents_duration(setup):
    rig, s = setup
    s.configure(rig.owner, rig.point["id"], policy("SUSTAINED_HIGH", duration_seconds=3600))
    for sequence in range(130):
        rig.accept(rig.row(sequence, f"100.{sequence:03d}", seconds=sequence))
    result = s.evaluate(rig.owner, rig.point["id"])
    assert result["samples_examined"] == 128
    assert result["created"] == []
    assert result["evidence_status"].endswith("WINDOW_BOUNDED")


@pytest.mark.parametrize(
    "method,suffix,body",
    [
        ("GET", "/alerts", None),
        ("GET", "/alert-rules", None),
        ("POST", "/alerts/evaluate", {}),
        ("PATCH", "/alert-rules", {"expected_version": 0, "rules": []}),
    ],
)
def test_staging_alert_capability_stays_disabled(monkeypatch, method, suffix, body):
    from cloud_support import clean_cloud_environment, staging

    clean_cloud_environment(monkeypatch)
    identity = FixtureIdentity()
    repository = MemoryRepository()
    with TestClient(
        create_app(
            staging(),
            verifier=identity,
            identities=identity,
            management_repository=repository,
            telemetry_projection=MemoryProjection(),
        )
    ) as client:
        r = client.request(
            method,
            "/api/v1/monitoring-points/" + "a" * 32 + suffix,
            headers={"Authorization": "Bearer owner-a"},
            json=body,
        )
        assert r.status_code == 403
        assert r.json()["error"]["code"] == "ALERTS_LOCAL_ONLY"
        assert r.headers["cache-control"] == "private, no-store"
        assert repository.records == {}

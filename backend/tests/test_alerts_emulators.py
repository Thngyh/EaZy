"""Genuine Firestore transactions/current Firebase identity/RTDB projection, no cloud."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from telemetry_support import Rig
from test_management_emulators import live  # noqa: F401

from eazy.alerts.models import ConfigureRules
from eazy.alerts.service import AlertService
from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.telemetry.rtdb import RtdbProjection

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_real_alert_transactions_exact_scope_replay_and_same_token_revocation(live):  # noqa: F811
    client, repository, actors = live
    rig = Rig(
        repository,
        RtdbProjection(Settings(_env_file=None, EAZY_ENV="test")),
        uid=actors["owner"][0],
        at=datetime.now(UTC) - timedelta(seconds=50),
    )
    service = AlertService(repository, lambda: rig.at)
    point = rig.point["id"]
    service.configure(
        rig.owner,
        point,
        ConfigureRules.model_validate(
            {
                "expected_version": 0,
                "rules": [
                    {
                        "kind": kind,
                        "threshold": "300",
                        "duration_seconds": 20,
                        "cooldown_seconds": 30,
                    }
                    for kind in ("HIGH_POWER", "SUSTAINED_HIGH")
                ],
            }
        ),
    )
    for n in range(4):
        assert rig.accept(rig.row(n, f"100.{n:03d}"))["quality"] == "ACCEPTED"
    path = f"/api/v1/monitoring-points/{point}"
    tenant = Principal(actors["tenant"][0], Role.TENANT)
    tenant_headers = actors["tenant"][1]
    assert client.get(path + "/alerts", headers=tenant_headers).status_code == 404
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 1)
    request = rig.management.submit_join(tenant, invite["code"])
    lease = rig.management.decide_join(rig.owner, request["id"], True, [], [point])
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: service.evaluate(rig.owner, point), range(2)))
    assert sum(len(result["created"]) for result in results) == 2
    history = client.get(path + "/alerts", headers=tenant_headers)
    assert history.status_code == 200
    assert {e["rule"] for e in history.json()["items"]} == {"HIGH_POWER", "SUSTAINED_HIGH"}
    original = history.json()["items"]
    result = client.post(path + "/alerts/evaluate", headers=tenant_headers, json={})
    assert result.status_code == 200 and result.json()["created"] == []
    assert client.get(path + "/alerts", headers=actors["other"][1]).status_code == 404
    assert (
        client.patch(
            path + "/alert-rules", headers=tenant_headers, json={"expected_version": 1, "rules": []}
        ).status_code
        == 403
    )
    rig.management.end_tenancy(rig.owner, lease["id"], 1, "Revocation regression")
    for suffix in ("/alerts", "/alert-rules"):
        assert client.get(path + suffix, headers=tenant_headers).status_code == 404
    assert (
        client.post(path + "/alerts/evaluate", headers=tenant_headers, json={}).status_code == 404
    )
    assert client.get(path + "/alerts", headers=actors["owner"][1]).json()["items"] == original

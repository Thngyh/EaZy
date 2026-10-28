"""Real Firebase Emulator authorization, financial isolation and CAS for Stage 5A."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from backend.tests.test_management_emulators import live  # noqa: F401

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]

FINANCIAL = (
    "wallets",
    "walletOperations",
    "ledgerTransactions",
    "walletTransactions",
    "financialDecisions",
    "financialAuditEvents",
)


def financial_snapshot(repository):
    return {
        collection: {
            snapshot.id: snapshot.to_dict()
            for snapshot in repository.client.collection(collection).stream()
        }
        for collection in FINANCIAL
    }


def test_real_pricing_preview_isolation_concurrency_and_tenant_revocation(live):  # noqa: F811
    client, repository, actors = live
    owner = actors["owner"][1]
    tenant = actors["tenant"][1]
    other = actors["other"][1]

    def post(route, header, body):
        response = client.post("/api/v1/" + route, headers=header, json=body)
        assert response.status_code in (200, 201), response.text
        return response.json()

    prop = post("properties", owner, {"name": "Stage 5A real emulator"})
    point = post(
        f"properties/{prop['id']}/monitoring-points",
        owner,
        {"name": "Independent test point", "prepaid_enabled": False},
    )
    invite = post(f"properties/{prop['id']}/join-codes", owner, {})
    request = post("join-requests", tenant, {"code": invite["code"]})
    lease = post(
        f"join-requests/{request['id']}/approve",
        owner,
        {"monitoring_point_ids": [point["id"]]},
    )
    path = f"/api/v1/monitoring-points/{point['id']}"
    now = datetime.now(ZoneInfo("Asia/Kuala_Lumpur"))
    future = datetime(now.year, now.month, 1, tzinfo=ZoneInfo("Asia/Kuala_Lumpur"))
    if future.month == 12:
        future = future.replace(year=future.year + 1, month=1)
    else:
        future = future.replace(month=future.month + 1)
    month = future.strftime("%Y-%m")
    body = {
        "mode": "CUSTOM_FIXED_RATE",
        "rate_rm_per_kwh": "0.50",
        "effective_month": month,
        "expected_version": 0,
    }
    before = financial_snapshot(repository)
    assert client.patch(path + "/pricing", headers=tenant, json=body).status_code == 403
    assert client.get(path + "/pricing", headers=other).status_code == 404
    response = client.patch(path + "/pricing", headers=owner, json=body)
    assert response.status_code == 200, response.text
    initial = response.json()
    assert initial["version"] == 1

    competing = [
        {**body, "rate_rm_per_kwh": "0.60", "expected_version": 1},
        {**body, "rate_rm_per_kwh": "0.70", "expected_version": 1},
    ]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda value: client.patch(path + "/pricing", headers=owner, json=value),
                competing,
            )
        )
    assert sorted(value.status_code for value in results) == [200, 409]
    history = client.get(path + "/pricing", headers=tenant)
    assert history.status_code == 200
    assert history.json()["version"] == 2
    assert len(history.json()["history"]) == 2
    assert history.json()["scheduled"]["supersedes_id"] == initial["id"]
    for _ in range(2):
        preview = client.get(path + "/billing/preview", headers=tenant)
        assert preview.status_code == 200
        assert preview.json()["non_posting"] is True
        assert preview.json()["rounded_preview_sen"] is None
    assert client.get(path + "/billing/preview", headers=other).status_code == 404
    assert financial_snapshot(repository) == before

    ended = post(f"tenancies/{lease['id']}/end", owner, {"expected_version": 1})
    assert ended["status"] == "ENDED"
    assert client.get(path + "/pricing", headers=tenant).status_code == 404
    assert client.get(path + "/billing/preview", headers=tenant).status_code == 404
    assert financial_snapshot(repository) == before

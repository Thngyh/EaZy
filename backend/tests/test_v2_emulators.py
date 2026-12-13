"""Genuine Auth/Firestore/RTDB transactions with an explicit future synthetic clock.

Ten independent predetermined trials. All outcomes/state are retained, never rerun
until green. No physical measurements, tariff backdating or cloud accounts.
"""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_management_emulators import live  # noqa: F401

from eazy.domain import Principal, Role
from eazy.main import create_app
from eazy.management.service import ManagementService
from eazy.pricing.billing import DemoBilling
from eazy.pricing.service import PricingService
from eazy.telemetry.models import Observation
from eazy.telemetry.service import TelemetryService

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


@pytest.mark.parametrize("trial", range(10))
def test_real_v2_auth_wallet_and_assessment_concurrency(live, trial):  # noqa: F811
    original, repo, actors = live
    auth = original.app.state.authentication
    settings = original.app.state.settings.model_copy(
        update={
            "financial_simulation": True,
            "test_verifier_uids": actors["other"][0],
            "control_demo_enabled": True,
        }
    )
    settings.validate_profile()
    owner_header, tenant_header = actors["owner"][1], actors["tenant"][1]
    actor = Principal(actors["owner"][0], Role.OWNER)
    evidence = {
        "trial": trial,
        "simulated": True,
        "clock": "FUTURE_SYNTHETIC_JANUARY_2027",
        "status": "RUNNING",
    }
    home = None
    with TestClient(
        create_app(
            settings,
            verifier=auth.verifier,
            identities=auth.identities,
            management_repository=repo,
            telemetry_projection=original.app.state.telemetry_projection,
        )
    ) as client:
        try:
            response = client.post(
                "/api/v1/properties",
                headers=owner_header,
                json={
                    "name": "Synthetic V2 property",
                    "usage": "RENTAL",
                    "billing_mode": "PREPAID",
                    "idempotency_key": "v2-emulator-" + uuid4().hex,
                },
            )
            assert response.status_code == 201, response.text
            prop = response.json()
            service = ManagementService(repo, clock=lambda: datetime(2026, 12, 31, 4, tzinfo=UTC))
            point = repo.run(lambda tx: service.effective_point(tx, actor, prop["id"]))
            meter = service.provision_local_device(
                actor, "Synthetic future test meter", uuid4().hex
            )
            point = service.bind_device(actor, point["id"], meter["id"], 1)
            PricingService(repo, lambda: datetime(2026, 12, 31, 4, tzinfo=UTC)).configure(
                actor,
                point["id"],
                {
                    "mode": "CUSTOM_FIXED_RATE",
                    "rate_rm_per_kwh": "0.50",
                    "effective_month": "2027-01",
                    "expected_version": 0,
                },
            )
            assert client.get("/api/v1/wallets/personal", headers=owner_header).status_code == 403
            home = next(
                w
                for w in client.get("/api/v1/wallets/home", headers=owner_header).json()["items"]
                if w["property_id"] == prop["id"]
            )
            response = client.post(
                "/api/v1/wallets/topup-requests",
                headers=owner_header,
                json={
                    "destination_wallet_id": home["id"],
                    "amount": "5.00",
                    "idempotency_key": "payment-" + uuid4().hex,
                },
            )
            assert response.status_code == 201
            op = response.json()

            def confirm(_):
                return client.post(
                    f"/api/v1/wallets/topup-requests/{op['id']}/confirm-demo",
                    headers=owner_header,
                    json={},
                )

            with ThreadPoolExecutor(max_workers=2) as pool:
                confirmed = list(pool.map(confirm, range(2)))
            evidence["confirmation_statuses"] = sorted(r.status_code for r in confirmed)
            assert evidence["confirmation_statuses"] == [200, 200]
            assert all(r.json()["status"] == "pending" for r in confirmed)
            assert (
                client.get(f"/api/v1/wallets/{home['id']}", headers=owner_header).json()[
                    "available_sen"
                ]
                == 0
            )
            evidence["client_confirmation_cannot_mint"] = True
            assert (
                client.post(
                    f"/api/v1/admin/topup-requests/{op['id']}/approve",
                    headers=owner_header,
                    json={"idempotency_key": "unauthorized_approval_0001"},
                ).status_code
                == 403
            )

            def approve(_):
                return client.post(
                    f"/api/v1/admin/topup-requests/{op['id']}/approve",
                    headers=actors["other"][1],
                    json={"idempotency_key": "verified_demo_approval_0001"},
                )

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(approve, range(2)))
            evidence["approval_statuses"] = sorted(r.status_code for r in results)
            assert evidence["approval_statuses"] == [200, 200]
            assert results[0].json()["transaction_id"] == results[1].json()["transaction_id"]
            evidence["independent_verifier_authenticated_by_emulator"] = True
            at = datetime(2027, 1, 1, 4, tzinfo=UTC)
            telemetry = TelemetryService(repo, original.app.state.telemetry_projection, lambda: at)
            for seq, energy in enumerate(["100", "102"]):
                at = datetime(2027, 1, 1, 4, tzinfo=UTC) + timedelta(seconds=seq * 120)
                value = Observation.model_validate(
                    {
                        "device_id": meter["id"],
                        "monitoring_point_id": point["id"],
                        "binding_id": point["active_binding_id"],
                        "energy_epoch": point["active_binding_id"],
                        "sequence": seq,
                        "measured_at": at.isoformat(),
                        "voltage_v": "300",
                        "current_a": "200",
                        "power_w": "60000",
                        "cumulative_kwh": energy,
                    }
                )
                assert telemetry.ingest_local(actor, value)["quality"] == "ACCEPTED"
            billing = DemoBilling(repo, settings, lambda: at)
            with ThreadPoolExecutor(max_workers=2) as pool:
                bills = list(pool.map(lambda _: billing.evaluate(actor, prop["id"]), range(2)))
            assert bills[0]["id"] == bills[1]["id"] and bills[0]["assessed_sen"] == 100
            assert (
                client.get(f"/api/v1/wallets/{home['id']}", headers=owner_header).json()[
                    "available_sen"
                ]
                == 400
            )
            code = client.post(
                f"/api/v1/properties/{prop['id']}/join-codes", headers=owner_header, json={}
            ).json()["code"]
            request = client.post(
                "/api/v1/join-requests", headers=tenant_header, json={"code": code}
            ).json()
            response = client.post(
                f"/api/v1/join-requests/{request['id']}/approve", headers=owner_header, json={}
            )
            assert response.status_code == 200, response.text
            assert response.json()["monitoring_point_ids"] == [point["id"]]
            assert (
                client.get(
                    f"/api/v1/properties/{prop['id']}/point", headers=tenant_header
                ).status_code
                == 200
            )
            assert (
                client.get(
                    f"/api/v1/properties/{prop['id']}/tenant-summary", headers=tenant_header
                ).status_code
                == 403
            )
            ledger = repo.run(
                lambda tx: tx.find("ledgerTransactions", {"wallet_ids": [home["id"]]}, limit=50)
            )
            assert len(ledger) == 2
            assert all(sum(e["delta_sen"] for e in row["entries"]) == 0 for row in ledger)
            evidence.update(
                status="PASS",
                ledger_count=len(ledger),
                assessed_sen=100,
                available_sen=400,
                duplicate_approval_same_transaction=True,
                balanced_ledger=True,
            )
        except Exception as error:
            evidence["status"] = "FAIL"
            evidence["error_type"] = type(error).__name__
            raise
        finally:
            if home is not None:
                try:
                    persisted = repo.run(lambda tx: tx.get("wallets", home["id"]))
                    entries = repo.run(
                        lambda tx: tx.find(
                            "ledgerTransactions", {"wallet_ids": [home["id"]]}, limit=50
                        )
                    )
                    evidence["database_state"] = {
                        "available_sen": persisted["available_sen"],
                        "wallet_version": persisted["version"],
                        "ledger_count": len(entries),
                        "entry_sums": [
                            sum(e["delta_sen"] for e in row["entries"]) for row in entries
                        ],
                        "ledger_sha256": hashlib.sha256(
                            json.dumps(entries, sort_keys=True).encode()
                        ).hexdigest(),
                    }
                    evidence["captured_before_service_cleanup"] = True
                except Exception as capture_error:
                    evidence["captured_before_service_cleanup"] = False
                    evidence["capture_error_type"] = type(capture_error).__name__
            else:
                evidence["captured_before_service_cleanup"] = False
            evidence["evidence_fingerprint"] = hashlib.sha256(
                json.dumps(evidence, sort_keys=True).encode()
            ).hexdigest()
            path = Path(os.environ["V2_EMULATOR_EVIDENCE_DIR"])
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
            with (path / f"trial-{trial:02}.json").open("x") as file:
                file.write(json.dumps(evidence, indent=2) + "\n")
            assert evidence["captured_before_service_cleanup"], (
                "Pre-cleanup database evidence unavailable"
            )


@pytest.mark.parametrize("trial", range(5))
def test_real_global_tenant_approval_guard(live, trial):  # noqa: F811
    client, repo, actors = live
    owner_header = actors["owner"][1]
    tenant_header = actors["tenant"][1]
    properties, requests = [], []
    for index in range(2):
        response = client.post(
            "/api/v1/properties",
            headers=owner_header,
            json={
                "name": f"Synthetic membership {index}",
                "usage": "RENTAL",
                "billing_mode": "MONITORING_ONLY",
                "idempotency_key": "membership_" + uuid4().hex,
            },
        )
        assert response.status_code == 201, response.text
        prop = response.json()
        properties.append(prop)
        code = client.post(
            f"/api/v1/properties/{prop['id']}/join-codes", headers=owner_header, json={}
        ).json()["code"]
        request = client.post("/api/v1/join-requests", headers=tenant_header, json={"code": code})
        assert request.status_code == 200, request.text
        requests.append(request.json())

    blocked_conversion = client.patch(
        f"/api/v1/properties/{properties[0]['id']}",
        headers=owner_header,
        json={
            "name": properties[0]["name"],
            "usage": "SELF_USE",
            "billing_mode": "MONITORING_ONLY",
            "expected_version": 1,
        },
    )
    assert blocked_conversion.status_code == 409
    assert blocked_conversion.json()["error"]["code"] == "PENDING_JOIN"

    def approve(request):
        return client.post(
            f"/api/v1/join-requests/{request['id']}/approve", headers=owner_header, json={}
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(approve, requests))
    active = repo.run(
        lambda tx: tx.find(
            "tenancies", {"tenant_uid": actors["tenant"][0], "status": "ACTIVE"}, limit=3
        )
    )
    assert sorted(r.status_code for r in results) == [200, 409]
    assert len(active) == 1
    assert active[0]["monitoring_point_ids"] == [
        next(p["monitoring_point_id"] for p in properties if p["id"] == active[0]["property_id"])
    ]
    destination = Path(os.environ["V2_EMULATOR_EVIDENCE_DIR"])
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (destination / f"membership-{trial:02}.json").open("x") as evidence_file:
        evidence_file.write(
            json.dumps(
                {
                    "trial": trial,
                    "statuses": sorted(r.status_code for r in results),
                    "active_tenancy_count": len(active),
                    "captured_before_cleanup": True,
                    "effective_point_matches": True,
                },
                indent=2,
            )
            + "\n"
        )


def test_real_pending_payment_and_removal_race(live):  # noqa: F811
    original, repo, actors = live
    auth = original.app.state.authentication
    settings = original.app.state.settings.model_copy(
        update={"financial_simulation": True, "test_verifier_uids": actors["other"][0]}
    )
    with TestClient(
        create_app(
            settings, verifier=auth.verifier, identities=auth.identities, management_repository=repo
        )
    ) as client:
        owner = actors["owner"][1]
        prop = client.post(
            "/api/v1/properties",
            headers=owner,
            json={
                "name": "Synthetic deletion race",
                "usage": "RENTAL",
                "billing_mode": "PREPAID",
                "idempotency_key": "removal_race_" + uuid4().hex,
            },
        ).json()
        home = client.get("/api/v1/wallets/home", headers=owner).json()["items"][0]
        op = client.post(
            "/api/v1/wallets/topup-requests",
            headers=owner,
            json={
                "destination_wallet_id": home["id"],
                "amount": "5.00",
                "idempotency_key": "funding_race_" + uuid4().hex,
            },
        ).json()
        with ThreadPoolExecutor(max_workers=2) as pool:
            funding = pool.submit(
                client.post,
                f"/api/v1/admin/topup-requests/{op['id']}/approve",
                headers=actors["other"][1],
                json={"idempotency_key": "approve_removal_race_01"},
            )
            removal = pool.submit(
                client.post,
                f"/api/v1/properties/{prop['id']}/remove",
                headers=owner,
                json={"expected_version": 1},
            )
            results = [funding.result(), removal.result()]
        state = repo.run(
            lambda tx: {
                "property_lifecycle": tx.get("properties", prop["id"])["lifecycle"],
                "available_sen": tx.get("wallets", home["id"])["available_sen"],
                "ledger_count": len(
                    tx.find("ledgerTransactions", {"wallet_ids": [home["id"]]}, limit=5)
                ),
            }
        )
        state.update(statuses=[r.status_code for r in results], captured_before_cleanup=True)
        with (Path(os.environ["V2_EMULATOR_EVIDENCE_DIR"]) / "removal-race.json").open("x") as file:
            file.write(json.dumps(state, indent=2) + "\n")
        assert state["statuses"] == [200, 409]
        assert state["property_lifecycle"] == "ACTIVE"
        assert state["available_sen"] == 500 and state["ledger_count"] == 1

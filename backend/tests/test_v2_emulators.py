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
from eazy.pricing.api import billing as billing_dependency
from eazy.pricing.billing import DemoBilling
from eazy.pricing.service import PricingService
from eazy.telemetry.models import Observation
from eazy.telemetry.service import TelemetryService

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_real_multi_owner_membership_named_transfer_and_push_preference(live):  # noqa: F811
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
        oh, other, tenant = (actors[name][1] for name in ("owner", "other", "tenant"))

        def post(path, headers, body):
            result = client.post("/api/v1/" + path, headers=headers, json=body)
            assert result.status_code in (200, 201), result.text
            return result.json()

        properties, leases = [], []
        for headers, name in ((oh, "Property 1"), (other, "Apple House")):
            prop = post(
                "properties",
                headers,
                {
                    "name": name,
                    "usage": "RENTAL",
                    "billing_mode": "PREPAID",
                    "idempotency_key": uuid4().hex,
                },
            )
            code = post(f"properties/{prop['id']}/join-codes", headers, {})["code"]
            request = post("join-requests", tenant, {"code": code})
            leases.append(post(f"join-requests/{request['id']}/approve", headers, {}))
            properties.append(prop)
        homes = client.get("/api/v1/wallets/home", headers=tenant).json()["items"]
        assert {wallet["property_name"] for wallet in homes} == {"Property 1", "Apple House"}
        selected = next(wallet for wallet in homes if wallet["property_name"] == "Apple House")
        personal = client.get("/api/v1/wallets/personal", headers=tenant).json()
        funding = post(
            "wallets/topup-requests",
            tenant,
            {
                "destination_wallet_id": personal["id"],
                "amount": "10.00",
                "idempotency_key": uuid4().hex,
            },
        )
        post(f"wallets/topup-requests/{funding['id']}/confirm-demo", tenant, {})
        post(
            f"admin/topup-requests/{funding['id']}/approve", other, {"idempotency_key": uuid4().hex}
        )
        transfer = post(
            "wallets/transfers",
            tenant,
            {
                "destination_wallet_id": selected["id"],
                "amount": "5.00",
                "idempotency_key": uuid4().hex,
            },
        )
        receipt = client.get(
            f"/api/v1/financial/receipts/{transfer['receipt_id']}", headers=tenant
        ).json()
        assert receipt["property_name"] == "Apple House" and receipt["amount_sen"] == 500
        assert (
            client.get(f"/api/v1/wallets/{selected['id']}", headers=other).json()["available_sen"]
            == 500
        )
        assert client.patch(
            "/api/v1/notifications/push-preference", headers=tenant, json={"enabled": True}
        ).json()["enabled"]
        assert (
            client.get("/api/v1/notifications/push-preview", headers=tenant).json()[
                "external_delivery"
            ]
            is False
        )
        post(
            f"tenancies/{leases[1]['id']}/end",
            other,
            {"expected_version": 1, "reason": "Synthetic test end"},
        )
        assert [
            p["id"] for p in client.get("/api/v1/properties", headers=tenant).json()["items"]
        ] == [properties[0]["id"]]


def test_real_tnb_current_month_personal_home_and_deduction(live):  # noqa: F811
    original, repo, actors = live
    auth = original.app.state.authentication
    settings = original.app.state.settings.model_copy(
        update={
            "financial_simulation": True,
            "test_verifier_uids": actors["other"][0],
        }
    )
    owner = Principal(actors["owner"][0], Role.OWNER)
    oh, th, vh = (actors[name][1] for name in ("owner", "tenant", "other"))
    at = datetime(2026, 12, 27, 4, tzinfo=UTC)

    def clock():
        return at

    with TestClient(
        create_app(
            settings,
            verifier=auth.verifier,
            identities=auth.identities,
            management_repository=repo,
            telemetry_projection=original.app.state.telemetry_projection,
        )
    ) as client:

        def post(path, headers, body):
            result = client.post("/api/v1/" + path, headers=headers, json=body)
            assert result.status_code in {200, 201}, result.text
            return result.json()

        prop = post(
            "properties",
            oh,
            {
                "name": "TNB synthetic property",
                "usage": "RENTAL",
                "billing_mode": "PREPAID",
                "idempotency_key": "tnb-" + uuid4().hex,
            },
        )
        service = ManagementService(repo, clock=clock)
        point = repo.run(lambda tx: service.effective_point(tx, owner, prop["id"]))
        meter = service.provision_local_device(owner, "Synthetic tariff meter", uuid4().hex)
        point = service.bind_device(owner, point["id"], meter["id"], 1)
        code = post(f"properties/{prop['id']}/join-codes", oh, {})["code"]
        join = post("join-requests", th, {"code": code})
        post(f"join-requests/{join['id']}/approve", oh, {})
        personal = client.get("/api/v1/wallets/personal", headers=th).json()
        home = next(
            w
            for w in client.get("/api/v1/wallets/home", headers=oh).json()["items"]
            if w["property_id"] == prop["id"]
        )

        def fund(wallet, headers, amount):
            request = post(
                "wallets/topup-requests",
                headers,
                {
                    "destination_wallet_id": wallet["id"],
                    "amount": amount,
                    "idempotency_key": "tnb-fund-" + uuid4().hex,
                },
            )
            assert (
                post(f"wallets/topup-requests/{request['id']}/confirm-demo", headers, {})["status"]
                == "pending"
            )
            assert (
                post(
                    f"admin/topup-requests/{request['id']}/approve",
                    vh,
                    {"idempotency_key": "tnb-verify-" + uuid4().hex},
                )["status"]
                == "posted"
            )

        fund(personal, th, "5.00")
        fund(home, oh, "1.00")
        transfer = {
            "destination_wallet_id": home["id"],
            "amount": "2.00",
            "idempotency_key": "tnb-transfer-" + uuid4().hex,
        }
        posted = post("wallets/transfers", th, transfer)
        assert posted["status"] == "posted"
        assert post("wallets/transfers", th, transfer)["transaction_id"] == posted["transaction_id"]
        telemetry = TelemetryService(repo, original.app.state.telemetry_projection, clock)

        def read(seq, energy):
            row = Observation.model_validate(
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
            assert telemetry.ingest_local(owner, row)["quality"] == "ACCEPTED"

        read(0, "100")
        at += timedelta(seconds=120)
        read(1, "102")
        at += timedelta(seconds=1)
        PricingService(repo, clock).configure(
            owner,
            point["id"],
            {
                "mode": "TNB_DOMESTIC_GENERAL",
                "rate_rm_per_kwh": None,
                "effective_month": "2026-12",
                "expected_version": 0,
            },
        )
        at += timedelta(seconds=59)
        read(2, "103")
        at += timedelta(seconds=120)
        read(3, "105")
        billing = DemoBilling(repo, settings, clock)
        bill = billing.evaluate(owner, prop["id"])
        assert bill["observed_kwh"] == "2" and bill["assessed_sen"] == 39
        assert billing.evaluate(owner, prop["id"]) == bill
        assert (
            client.get(f"/api/v1/wallets/{home['id']}", headers=oh).json()["available_sen"] == 261
        )
        assert (
            client.get(f"/api/v1/wallets/{personal['id']}", headers=th).json()["available_sen"]
            == 300
        )
        for seq in range(4, 13):
            at += timedelta(seconds=120)
            read(seq, str(105 + 2 * (seq - 3)))
        assert billing.evaluate(owner, prop["id"])["outstanding_sen"] == 89
        at = datetime(2027, 1, 1, tzinfo=UTC)
        closed = billing.evaluate(owner, prop["id"], "2026-12", close=True)
        assert (closed["assessed_sen"], closed["collected_sen"], closed["outstanding_sen"]) == (
            389,
            300,
            89,
        )
        assert sum(closed["components"].values()) == 389
        fund(home, oh, "1.00")
        assert (
            client.get(f"/api/v1/wallets/{home['id']}", headers=oh).json()["available_sen"] == 100
        )
        payment = {
            "bill_ids": [closed["id"]],
            "expected_total_sen": 89,
            "idempotency_key": "tnb-manual-" + uuid4().hex,
        }
        paid = post(f"properties/{prop['id']}/bills/pay", th, payment)
        assert paid["status"] == "posted" and paid["settled_sen"] == 89
        assert post(f"properties/{prop['id']}/bills/pay", th, payment) == paid
        assert (
            client.get(f"/api/v1/wallets/{home['id']}", headers=th).json()["available_sen"] == 100
        )
        assert (
            client.get(f"/api/v1/wallets/{personal['id']}", headers=th).json()["available_sen"]
            == 211
        )
        assert billing.bill(owner, prop["id"], closed["id"])["outstanding_sen"] == 0
        assert client.get(f"/api/v1/wallets/{personal['id']}", headers=oh).status_code == 404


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
def test_real_independent_tenant_property_approval_guards(live, trial):  # noqa: F811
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
    assert sorted(r.status_code for r in results) == [200, 200]
    assert len(active) == 2
    leases_by_property = {lease["property_id"]: lease for lease in active}
    assert set(leases_by_property) == {prop["id"] for prop in properties}
    for prop in properties:
        lease = leases_by_property[prop["id"]]
        assert lease["monitoring_point_ids"] == [prop["monitoring_point_id"]]
        point = client.get(f"/api/v1/properties/{prop['id']}/point", headers=tenant_header)
        assert point.status_code == 200 and point.json()["id"] == prop["monitoring_point_id"]
    # Replaying the same approval cannot create another active tenancy.
    replay = approve(requests[0])
    assert replay.status_code == 200
    assert replay.json()["id"] == leases_by_property[properties[0]["id"]]["id"]
    code = client.post(
        f"/api/v1/properties/{properties[0]['id']}/join-codes", headers=owner_header, json={}
    ).json()["code"]
    duplicate = client.post("/api/v1/join-requests", headers=tenant_header, json={"code": code})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "ACTIVE_TENANCY_EXISTS"
    ended = client.post(
        f"/api/v1/tenancies/{replay.json()['id']}/end",
        headers=owner_header,
        json={"expected_version": 1, "reason": "Synthetic independent leave"},
    )
    assert ended.status_code == 200
    assert (
        client.get(
            f"/api/v1/properties/{properties[0]['id']}/point", headers=tenant_header
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/properties/{properties[1]['id']}/point", headers=tenant_header
        ).status_code
        == 200
    )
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
                    "duplicate_membership_blocked": True,
                    "independent_revocation_verified": True,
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
        assert state["statuses"][0] == 200
        assert state["statuses"][1] in (200, 409)
        assert state["property_lifecycle"] == (
            "REMOVED" if state["statuses"][1] == 200 else "ACTIVE"
        )
        assert state["available_sen"] == 500 and state["ledger_count"] == 1
        # Pending funding may win the race. Once settled, credit is never a blocker.
        archived = client.post(
            f"/api/v1/properties/{prop['id']}/remove",
            headers=owner,
            json={"expected_version": 1},
        )
        assert archived.status_code == 200
        records = client.get("/api/v1/properties/archived", headers=owner).json()["items"]
        retained = next(item for item in records if item["id"] == prop["id"])
        assert retained["retained_balance_sen"] == 500
        assert retained["home_wallet_id"] == home["id"]
        assert (
            client.get(f"/api/v1/wallets/{home['id']}", headers=owner).json()["available_sen"]
            == 500
        )


@pytest.mark.parametrize("trial", range(3))
def test_real_tnb_year_rollover_and_competing_outstanding_payments(live, trial):  # noqa: F811
    original, repo, actors = live
    auth = original.app.state.authentication
    settings = original.app.state.settings.model_copy(
        update={"financial_simulation": True, "test_verifier_uids": actors["other"][0]}
    )
    owner = Principal(actors["owner"][0], Role.OWNER)
    oh, th, vh = (actors[name][1] for name in ("owner", "tenant", "other"))
    at = datetime(2026, 12, 31, 15, 58, tzinfo=UTC)

    def clock():
        return at

    with TestClient(
        create_app(
            settings,
            verifier=auth.verifier,
            identities=auth.identities,
            management_repository=repo,
            telemetry_projection=original.app.state.telemetry_projection,
        )
    ) as client:

        def post(path, headers, body):
            response = client.post("/api/v1/" + path, headers=headers, json=body)
            assert response.status_code in {200, 201}, response.text
            return response.json()

        prop = post(
            "properties",
            oh,
            {
                "name": f"Synthetic TNB year rollover {trial}",
                "usage": "RENTAL",
                "billing_mode": "PREPAID",
                "idempotency_key": uuid4().hex,
            },
        )
        pid = prop["id"]
        management = ManagementService(repo, clock=clock)
        point = repo.run(lambda tx: management.effective_point(tx, owner, pid))
        meter = management.provision_local_device(owner, "Synthetic rollover meter", uuid4().hex)
        point = management.bind_device(owner, point["id"], meter["id"], 1)
        PricingService(repo, clock).configure(
            owner,
            point["id"],
            {
                "mode": "TNB_DOMESTIC_GENERAL",
                "rate_rm_per_kwh": None,
                "effective_month": "2026-12",
                "expected_version": 0,
            },
        )
        invite = post(f"properties/{pid}/join-codes", oh, {})
        request = post("join-requests", th, {"code": invite["code"]})
        post(f"join-requests/{request['id']}/approve", oh, {})
        home = client.get("/api/v1/wallets/home", headers=oh).json()["items"][0]
        personal = client.get("/api/v1/wallets/personal", headers=th).json()

        telemetry = TelemetryService(repo, original.app.state.telemetry_projection, clock)
        billing = DemoBilling(repo, settings, clock)
        client.app.dependency_overrides[billing_dependency] = lambda: billing

        def reading(sequence, energy):
            receipt = telemetry.ingest_local(
                owner,
                Observation.model_validate(
                    {
                        "device_id": meter["id"],
                        "monitoring_point_id": point["id"],
                        "binding_id": point["active_binding_id"],
                        "energy_epoch": point["active_binding_id"],
                        "sequence": sequence,
                        "measured_at": at.isoformat(),
                        "voltage_v": "300",
                        "current_a": "200",
                        "power_w": "60000",
                        "cumulative_kwh": energy,
                    }
                ),
            )
            assert receipt["quality"] == "ACCEPTED"

        reading(0, "100")
        at += timedelta(minutes=1)
        reading(1, "101")
        at += timedelta(minutes=2)  # This 2 kWh interval spans the MYT year boundary.
        reading(2, "103")
        at += timedelta(minutes=1)
        reading(3, "104")
        december = billing.evaluate(owner, pid, "2026-12", close=True)
        january_open = billing.evaluate(owner, pid)
        assert december["observed_kwh"] == january_open["observed_kwh"] == "1"
        assert december["billing_coverage"]["has_unallocated"]
        assert january_open["billing_coverage"]["has_unallocated"]
        at = datetime(2027, 2, 1, tzinfo=UTC)
        january = billing.evaluate(owner, pid, "2027-01", close=True)
        for month in (december, january):
            assert (month["assessed_sen"], month["collected_sen"], month["outstanding_sen"]) == (
                19,
                0,
                19,
            )
            assert sum(month["components"].values()) == 19
            assert billing.evaluate(owner, pid, month["period_key"], close=True) == month

        def balance(wallet, headers):
            return client.get(f"/api/v1/wallets/{wallet['id']}", headers=headers).json()[
                "available_sen"
            ]

        def fund(wallet, headers, amount):
            funding = post(
                "wallets/topup-requests",
                headers,
                {
                    "destination_wallet_id": wallet["id"],
                    "amount": amount,
                    "idempotency_key": uuid4().hex,
                },
            )
            post(f"wallets/topup-requests/{funding['id']}/confirm-demo", headers, {})
            approved = post(
                f"admin/topup-requests/{funding['id']}/approve",
                vh,
                {"idempotency_key": uuid4().hex},
            )
            assert approved["status"] == "posted" and approved["settled_sen"] == 0

        bill_ids = [december["id"], january["id"]]
        payment = {"bill_ids": bill_ids, "expected_total_sen": 38}
        fund(home, oh, "0.20")
        fund(personal, th, "1.00")
        failed = post(
            f"properties/{pid}/bills/pay", oh, {**payment, "idempotency_key": uuid4().hex}
        )
        assert failed["status"] == "failed" and failed["settled_sen"] == 0
        assert balance(home, oh) == 20 and balance(personal, th) == 100
        assert all(billing.bill(owner, pid, bid)["outstanding_sen"] == 19 for bid in bill_ids)

        fund(home, oh, "0.80")
        assert balance(home, oh) == 100 and balance(personal, th) == 100
        assert all(billing.bill(owner, pid, bid)["outstanding_sen"] == 19 for bid in bill_ids)

        requests = [(headers, {**payment, "idempotency_key": uuid4().hex}) for headers in (oh, th)]

        def pay(selection):
            headers, body = selection
            return client.post(f"/api/v1/properties/{pid}/bills/pay", headers=headers, json=body)

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(pay, requests))
        assert sorted(response.status_code for response in responses) == [200, 409], [
            response.json() for response in responses
        ]
        winner = next(
            index for index, response in enumerate(responses) if response.status_code == 200
        )
        posted = responses[winner].json()
        assert posted["status"] == "posted" and posted["settled_sen"] == 38
        assert responses[1 - winner].json()["error"]["code"] == "BILL_NOT_PAYABLE"
        assert pay(requests[winner]).json() == posted
        assert (balance(home, oh), balance(personal, th)) == (
            (62, 100) if winner == 0 else (100, 62)
        )

        for bid in bill_ids:
            detail = billing.bill(owner, pid, bid)
            assert detail["outstanding_sen"] == 0 and detail["collected_sen"] == 19
            assert len(detail["settlements"]) == 1
            assert detail["settlements"][0]["amount_sen"] == 19
        entries = repo.run(lambda tx: tx.get("ledgerTransactions", posted["transaction_id"]))[
            "entries"
        ]
        assert sum(entry["delta_sen"] for entry in entries) == 0
        assert sorted(entry["delta_sen"] for entry in entries) == [-38, 19, 19]

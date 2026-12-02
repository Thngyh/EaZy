"""Real production UI acceptance for management, invitation, binding and Wallet.

Only the genuine Firebase Web SDK/local emulators are used. Data creation and
funding are explicit synthetic UI operations; logical provisioning stays in the
trusted test operator, matching the existing product contract.
"""

import json
import re
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "scripts"))
    from account_web_acceptance import OUT, SECRETS, Journey, safe
    from playwright.sync_api import sync_playwright

    private = json.loads((OUT / "demo/private-synthetic-logins.json").read_text())

    class LocalJourney(Journey):
        def api(self, method, path, body=None):
            return self.sdk(
                "if(!user)throw Error('No local user');"
                "const r=await fetch('http://localhost:18000/api/v1/'+arg.path,{"
                "method:arg.method,headers:{Authorization:'Bearer '+await user.getIdToken(),"
                "'Content-Type':'application/json'},"
                "...(arg.body===null?{}:{body:JSON.stringify(arg.body)})});"
                "return {status:r.status,data:await r.json()};",
                {"method": method, "path": path, "body": body},
            )

    def home(c):
        c.page.goto("http://127.0.0.1:8145", wait_until="load")
        c.semantics()
        button = c.page.get_by_role("button", name="Open your workspace", exact=True)
        button.wait_for(timeout=20000)
        button.click()
        c.dashboard()

    def post_ui(c, path, action):
        with c.page.expect_response(
            lambda r: r.request.method == "POST" and r.url.endswith("/api/v1/" + path),
            timeout=25000,
        ) as response:
            action()
        result = response.value
        assert result.status in {200, 201}, f"Actual UI request failed: HTTP{result.status}"
        return result.json()

    def create(c, button, path, name, prepaid=False):
        c.click(button)
        c.fill("Name", name)
        if prepaid:
            c.page.get_by_role("checkbox", name=re.compile("Prepaid enabled")).click()
        result = post_ui(c, path, lambda: c.click("Save"))
        assert result["name"] == name
        # Card titles are accessible group names (with merged descriptions), not DOM text.
        if button == "Create property":
            c.text(name).wait_for(timeout=15000)
        else:
            c.page.get_by_role("group", name=re.compile("^" + re.escape(name))).first.wait_for(
                timeout=15000
            )
        return result

    cases = []
    journeys = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/lib/chromium/chromium",
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        try:
            for label, role, width in [("owner", "OWNER", 1440), ("tenant", "TENANT", 390)]:
                c = LocalJourney(
                    browser, "software-" + label, role, viewport={"width": width, "height": 1000}
                )
                c.email, c.password, c.uid = [
                    private[label][k] for k in ("email", "password", "uid")
                ]
                SECRETS.extend([c.password, private[label]["token"]])
                journeys.append(c)
                held = []
                if role == "OWNER":

                    def hold_genuine_sdk(route, request, *, current=c, held_flags=held):
                        if not held_flags:
                            # Hold, never replace, the genuine SDK response. The real
                            # Loading UI must render before Firebase can finish.
                            current.semantics()
                            current.text("Loading…").wait_for(timeout=10000)
                            assert (
                                current.page.get_by_role(
                                    "button", name="Open your workspace", exact=True
                                ).count()
                                == 0
                            )
                            current.shot("genuine-sdk-pending-visible-progress")
                            held_flags.append(True)
                        route.continue_()

                    c.ctx.route(
                        "https://www.gstatic.com/firebasejs/12.12.0/firebase-app.js",
                        hold_genuine_sdk,
                    )
                c.new_page()
                if role == "OWNER":
                    assert held == [True]
                    c.record(
                        "actual_loading_UI_before_genuine_SDK_release_no_fixture_or_auth_bypass"
                    )
                c.login(c.password)
                c.dashboard()
            owner, tenant = journeys
            owner.stage = "actual-property-room-monitoring-point-forms"
            owner.nav("Properties")
            prop = create(owner, "Create property", "properties", "UI synthetic acceptance home")
            owner.text(prop["name"]).click()
            owner.text("Property workspace").wait_for(timeout=15000)
            unit = create(
                owner, "Create unit", f"properties/{prop['id']}/units", "UI synthetic room"
            )
            owner.text("Monitoring points").click()
            point = create(
                owner,
                "Create monitoring point",
                f"properties/{prop['id']}/monitoring-points",
                "UI synthetic prepaid point",
                prepaid=True,
            )
            assert point["prepaid_enabled"] is True and point["active_binding_id"] is None
            owner.shot("actual-created-property-room-point")
            owner.record(
                "real_UI_property_unit_prepaid_configuration_without_physical_coverage_claim"
            )
            owner.stage = "actual-logical-assignment"
            owner.click("Assign / replace device")
            assigned = post_ui(
                owner,
                f"monitoring-points/{point['id']}/device-bindings",
                lambda: owner.text("Unassigned software acceptance device").click(),
            )
            assert assigned["active_binding_id"] and assigned["version"] == point["version"] + 1
            owner.record("operator_provisioned_local_logical_device_assigned_through_real_UI")
            owner.stage = "private-invitation"
            owner.text(
                "Invitations",
            ).click()
            invitation = post_ui(
                owner,
                f"properties/{prop['id']}/join-codes",
                lambda: owner.click("Create invitation"),
            )
            SECRETS.append(invitation["code"])
            owner.click("Close")
            tenant.stage = "actual-join-request"
            tenant.nav("Properties")
            tenant.click("Join property / requests")
            tenant.fill("Private invitation code", invitation["code"])
            request = post_ui(tenant, "join-requests", lambda: tenant.click("Submit join request"))
            assert request["status"] == "PENDING"
            assert tenant.api("GET", f"monitoring-points/{point['id']}")["status"] == 404
            owner.stage = "actual-scope-approval"
            owner.text(
                "Requests",
            ).click()
            owner.click("Refresh workspace")
            owner.click("Approve scopes")
            owner.page.get_by_role("checkbox", name=unit["name"], exact=True).click()
            owner.page.get_by_role("checkbox", name=point["name"], exact=True).click()
            lease = post_ui(
                owner, f"join-requests/{request['id']}/approve", lambda: owner.click("Approve")
            )
            assert lease["monitoring_point_ids"] == [point["id"]] and lease["unit_ids"] == [
                unit["id"]
            ]
            assert tenant.api("GET", f"monitoring-points/{point['id']}")["status"] == 200
            owner.record("real_UI_invitation_and_explicit_scope_approval")
            tenant.record("pending_denied_then_authorized_only_after_Owner_approval")
            tenant.stage = "actual-manual-simulated-wallet"
            home(tenant)
            tenant.nav("Finance")
            tenant.page.get_by_role("button", name=re.compile("^Personal Wallet")).first.click()
            tenant.click("Request simulated top-up")
            tenant.fill("Amount (MYR)", "100")
            topup = post_ui(
                tenant,
                "wallets/topup-requests",
                lambda: tenant.click("Confirm simulated operation"),
            )
            assert topup["status"] == "pending" and topup["amount_sen"] == 10000
            owner.stage = "isolated-verifier-real-UI"
            owner.page.goto("http://127.0.0.1:8145/#/test-admin", wait_until="load")
            owner.semantics()
            owner.text("Test administrator · simulated funding").wait_for(timeout=20000)
            posted = post_ui(
                owner,
                f"admin/topup-requests/{topup['id']}/approve",
                lambda: owner.click("Approve simulated credit"),
            )
            assert posted["status"] == "posted"
            personal = tenant.api("GET", "wallets/personal")
            assert personal["status"] == 200 and personal["data"]["available_sen"] == 10000
            history = tenant.api("GET", f"wallets/{personal['data']['id']}/transactions")["data"][
                "items"
            ]
            assert len(history) == 1 and history[0]["transaction_id"] == posted["transaction_id"]
            home(tenant)
            tenant.nav("Finance")
            tenant.page.get_by_role("button", name=re.compile("^Personal Wallet")).first.click()
            tenant.click("Transaction history")
            tenant.text("Transaction history").wait_for(timeout=15000)
            tenant.shot("actual-posted-manual-simulated-wallet-history")
            tenant.record("real_UI_manual_request_separate_verifier_and_exactly_one_history_entry")
            owner.stage = "actual-tenancy-revocation"
            home(owner)
            owner.nav("Properties")
            owner.text(prop["name"]).click()
            owner.text("Tenancies").click()
            owner.click("End tenancy")
            post_ui(owner, f"tenancies/{lease['id']}/end", lambda: owner.click("Confirm"))
            assert tenant.api("GET", f"monitoring-points/{point['id']}")["status"] == 404
            assert tenant.api("GET", f"wallets/{personal['data']['id']}")["status"] == 200
            owner.record("real_UI_revocation_does_not_revoke_Tenant_personal_wallet")
            tenant.record("same_token_revoked_point_scope_personal_wallet_remains_owned")
            for c in journeys:
                home(c)
                c.signout()
                c.login(c.password)
                c.dashboard()
                assert not c.errors and not c.external
                c.record("actual_logout_login_session_recovery")
                c.save("PASS")
                cases.append({"role": c.role, "status": "PASS", "steps": len(c.steps)})
        except Exception as error:
            for c in journeys:
                try:
                    c.shot("failure-before-cleanup")
                    (OUT / (c.name + "-failure-aria-private.txt")).write_text(
                        safe(c.page.locator("body").aria_snapshot()) + "\n"
                    )
                    c.save("FAIL", safe(error))
                except Exception:
                    pass
            cases.append(
                {
                    "status": "FAIL",
                    "error": safe(error),
                    "stages": {c.role: c.stage for c in journeys},
                }
            )
        finally:
            for c in journeys:
                c.ctx.close()
            browser.close()
    (OUT / "software-browser-summary.json").write_text(json.dumps(cases, indent=2) + "\n")
    print(json.dumps(cases))
    return 0 if len(cases) == 2 and all(c["status"] == "PASS" for c in cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())

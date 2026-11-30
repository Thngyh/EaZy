"""Actual Flutter/main.dart + real Web SDK + local API, two authorized accounts."""

import hashlib
import json
import re
import sys
import time
from pathlib import Path
from uuid import uuid4


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "scripts"))
    from account_web_acceptance import OUT, SECRETS, Journey, safe
    from playwright.sync_api import sync_playwright

    private = json.loads((OUT / "demo/private-synthetic-logins.json").read_text())
    resources = json.loads((OUT / "pilot-resources.json").read_text())
    point = resources["control_point_id"]
    base = "monitoring-points/" + point + "/demonstrations/control"

    class DemoJourney(Journey):
        def api(self, method, path, body=None):
            return self.sdk(
                "if(!user)throw Error('No demo user');"
                "const r=await fetch('http://localhost:18000/api/v1/'+arg.path,{"
                "method:arg.method,headers:{Authorization:'Bearer '+await user.getIdToken(),"
                "'Content-Type':'application/json'},"
                "...(arg.body===null?{}:{body:JSON.stringify(arg.body)})});"
                "return {status:r.status,data:await r.json()};",
                {"method": method, "path": path, "body": body},
            )

    def move(c, amount):
        c.page.mouse.move(
            c.page.viewport_size["width"] * 0.8, c.page.viewport_size["height"] * 0.75
        )
        c.page.mouse.wheel(0, amount)
        c.page.wait_for_timeout(150)

    def seek(c, label, button=False):
        for direction in [1, -1, 1]:
            for _ in range(12):
                target = (
                    c.page.get_by_role("button", name=label, exact=True)
                    if button
                    # Flutter combines adjacent Text widgets into one semantic label.
                    # Locate the actual rendered label, including its surrounding lines.
                    else c.page.get_by_text(label, exact=False).or_(
                        c.page.get_by_label(label, exact=False)
                    )
                )
                if target.count():
                    box = target.first.bounding_box()
                    if box and 100 < box["y"] < c.page.viewport_size["height"] - 100:
                        return target.first
                move(c, 300 * direction)
        raise AssertionError("Rendered control not visible: " + label)

    def click(c, label):
        seek(c, label, True).click(timeout=5000)
        c.page.wait_for_timeout(180)

    def seen(c, label):
        seek(c, label)

    def open_point(c, name="Shared fictional prepaid"):
        c.nav("Supply status")
        for _ in range(6):
            target = c.page.get_by_role("button", name=re.compile("Select property"))
            if target.count():
                break
            move(c, 250)
        target.click(timeout=15000)
        c.text("FYP synthetic pilot home").click(timeout=10000)
        for _ in range(10):
            target = c.page.get_by_role("button", name=re.compile(re.escape(name)))
            if target.count() and target.first.is_visible():
                try:
                    target.first.click(timeout=1000)
                    break
                except Exception:
                    pass
            move(c, 300)
        else:
            raise AssertionError("Authorized point could not be opened")
        c.page.get_by_role("heading", name="Supply demo · simulated", exact=True).wait_for(
            timeout=15000
        )

    def start(c, scenario=None):
        if scenario:
            for _ in range(15):
                selector = c.page.get_by_role("button", name=re.compile("New demo scenario"))
                if selector.count():
                    try:
                        selector.first.click(timeout=1000)
                        break
                    except Exception:
                        pass
                move(c, -300)
            c.text(scenario).click(timeout=5000)
        click(c, "Start selected scenario")
        c.click("Confirm simulation")
        seen(c, "Fictional point scenario")
        value = c.api("GET", base)
        assert value["status"] == 200 and value["data"]["available"] is True
        assert (
            value["data"]["non_posting"] is True
            and value["data"]["physically_confirmed_supply"] == "UNKNOWN"
        )
        return value["data"]

    results = []
    cases = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path="/usr/lib/chromium/chromium",
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        owner = tenant = None
        try:
            for label, role, width in [("owner", "OWNER", 1440), ("tenant", "TENANT", 390)]:
                c = DemoJourney(
                    browser, "control-" + label, role, viewport={"width": width, "height": 1000}
                )
                cases.append(c)
                c.email, c.password, c.uid = [
                    private[label][k] for k in ("email", "password", "uid")
                ]
                SECRETS.extend([c.password, private[label]["token"]])
                c.new_page()
                c.stage = "actual-sdk-login"
                c.login(c.password)
                c.dashboard()
                identity = c.identity()
                assert identity["uid"] == c.uid and identity["role"] == role
                c.record("genuine_SDK_login_and_authoritative_dashboard", role=role, width=width)
                open_point(c)
                if role == "OWNER":
                    owner = c
                else:
                    tenant = c
            assert owner is not None and tenant is not None
            owner.stage = "owner-start-and-stop"
            initial = start(owner)
            click(owner, "Simulate Owner Stop")
            owner.click("Confirm simulation")
            seen(owner, "Owner Stop: Active")
            owner.shot("fictional-stopped-owner-desktop")
            owner.record("actual_owner_start_and_confirmed_synthetic_stop")
            tenant.stage = "post-effect503-safe-retry"
            # Refresh actual server state, then record only non-secret synthetic action payloads.
            tenant.page.get_by_role("button", name="Refresh demonstration", exact=True).click()
            seen(tenant, "Fictional point scenario")
            payloads = []

            def record_request(request):
                if request.method == "POST" and request.url.endswith(
                    "/demonstrations/control/actions"
                ):
                    body = request.post_data_json
                    if body.get("action") == "TENANT_TOP_UP":
                        payloads.append(body)

            tenant.page.on("request", record_request)
            click(tenant, "Simulate RM10 top-up")
            tenant.click("Confirm simulation")
            seen(tenant, "The demo action outcome is unconfirmed. Retry the same action safely.")
            tenant.shot("genuine-injected503")
            click(tenant, "Retry")
            seen(tenant, "RM110.00")
            assert len(payloads) == 2 and payloads[0] == payloads[1]
            value = tenant.api("GET", base)
            assert value["status"] == 200
            state = value["data"]
            assert state["fixture_available_sen"] == 11000 and state["owner_stop"] is True
            assert state["session_id"] == initial["session_id"] and state["desired"] == "OFF"
            assert sum(r["kind"] == "SIMULATED_TOP_UP" for r in state["history"]) == 1
            assert state["physically_confirmed_supply"] == "UNKNOWN"
            tenant.record(
                "real_HTTP503_after_synthetic_effect_same_key_retry_once",
                payload_sha256=hashlib.sha256(
                    json.dumps(payloads[0], sort_keys=True).encode()
                ).hexdigest(),
                fictional_credit_sen=11000,
            )
            tenant.shot("tenant-mobile-credit-and-owner-stop")
            forbidden = tenant.api(
                "POST",
                base + "/actions",
                {
                    "session_id": state["session_id"],
                    "operation_key": uuid4().hex,
                    "action": "OWNER_RESTORE",
                    "confirmed": True,
                },
            )
            assert forbidden["status"] == 403
            tenant.record("genuine_Tenant_token_cannot_restore_or_control", status=403)
            deadline = time.monotonic() + 20
            while "RM110.00" not in owner.page.locator("body").aria_snapshot():
                if time.monotonic() > deadline:
                    raise AssertionError("Owner actual poll did not show shared synthetic credit")
                owner.page.wait_for_timeout(250)
            owner.record("real_Owner_poll_observes_same_demo_and_preserved_stop")
            owner.stage = "refresh-retains-demo"
            owner.page.reload(wait_until="load")
            owner.semantics()
            owner.page.get_by_role("button", name="Open your workspace", exact=True).wait_for(
                timeout=20000
            )
            owner.click("Open your workspace")
            owner.dashboard()
            open_point(owner)
            seen(owner, "Owner Stop: Active")
            assert owner.api("GET", base)["data"]["session_id"] == initial["session_id"]
            owner.record("actual_browser_refresh_restores_server_demo_without_new_role_or_reset")
            owner.stage = "safety-restore-blocked"
            start(owner, "Fictional safety lock")
            click(owner, "Simulate Owner Stop")
            owner.click("Confirm simulation")
            click(owner, "Simulate restoration")
            owner.click("Confirm simulation")
            seen(owner, "Restoration stays blocked by zero credit or a safety lock.")
            blocked = owner.api("GET", base)["data"]
            assert blocked["safety_lock"] and blocked["owner_stop"] and blocked["desired"] == "OFF"
            owner.shot("safety-blocked-restoration")
            owner.record("actual_API_and_UI_restoration_cannot_clear_safety_or_owner_stop")
            owner.stage = "expiry-offline-and-fictional-observation"
            start(owner, "Positive fictional credit")
            click(owner, "Queue simulated command")
            click(owner, "Advance demo past expiry")
            seen(owner, "On · Demo command expired")
            expired = owner.api("GET", base)["data"]
            assert (
                expired["commands"][-1]["status"] == "EXPIRED"
                and expired["simulated_confirmed_supply"] == "UNKNOWN"
            )
            click(owner, "Queue simulated command")
            click(owner, "Simulate delivery")
            assert owner.api("GET", base)["data"]["commands"][-1]["attempts"] == 0
            click(owner, "Simulate connection")
            click(owner, "Simulate delivery")
            assert owner.api("GET", base)["data"]["simulated_confirmed_supply"] == "UNKNOWN"
            click(owner, "Confirm simulated observation")
            observed = owner.api("GET", base)["data"]
            assert (
                observed["simulated_confirmed_supply"] == "ON"
                and observed["physically_confirmed_supply"] == "UNKNOWN"
            )
            owner.shot("fictional-confirmation-physical-unknown")
            owner.record("expired_commands_and_offline_do_not_execute_receipt_is_not_observation")
            tenant.stage = "same-token-scope-revocation"
            tenant.page.get_by_role("button", name="Refresh demonstration", exact=True).click()
            seen(tenant, "Fictional point scenario")
            with tenant.page.expect_response(
                lambda r: (
                    r.request.method == "GET"
                    and r.url.endswith("/demonstrations/control")
                    and r.status == 404
                ),
                timeout=30000,
            ):
                ended = owner.api(
                    "POST",
                    "tenancies/" + resources["tenancy_id"] + "/end",
                    {"expected_version": 1, "reason": "Local synthetic demo revocation"},
                )
                assert ended["status"] == 200
            deadline = time.monotonic() + 10
            while "Fictional credit" in tenant.page.locator("body").aria_snapshot():
                if time.monotonic() > deadline:
                    raise AssertionError("Revoked cached demo credit remained visible")
                tenant.page.wait_for_timeout(100)
            assert tenant.api("GET", base)["status"] == 404
            tenant.shot("same-token-revoked-demo-cleared")
            tenant.record("actual_current_tenancy_end_same_token404_clears_all_demo_credit")
            for c in cases:
                assert not c.external and not c.errors
                assert any(
                    e.get("host") == "www.gstatic.com" and e.get("status") == 200 for e in c.events
                )
                c.save("PASS")
                results.append({"role": c.role, "status": "PASS"})
        except Exception as error:
            for c in cases:
                try:
                    c.shot("failure")
                    (OUT / (c.name + "-failure-aria.txt")).write_text(
                        safe(c.page.locator("body").aria_snapshot()) + "\n"
                    )
                    c.save("FAIL", safe(error))
                except Exception:
                    pass
            results = [
                {"role": c.role, "status": "FAIL", "stage": c.stage, "error": safe(error)}
                for c in cases
            ]
        finally:
            for c in cases:
                c.ctx.close()
            browser.close()
    (OUT / "control-browser-summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results))
    return 0 if len(results) == 2 and all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

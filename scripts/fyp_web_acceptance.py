"""Actual release Flutter/Firebase Web SDK FYP report/alert acceptance; demo only."""

import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from account_web_acceptance import OUT, SECRETS, safe
from account_web_acceptance import Journey as AccountJourney
from playwright.sync_api import sync_playwright

API_BASE = os.environ.get("EAZY_BROWSER_API_URL", "http://localhost:8100/api/v1")
_api = urlsplit(API_BASE)
if (
    _api.scheme != "http"
    or _api.hostname not in {"localhost", "127.0.0.1"}
    or _api.port not in {8100, 18000}
    or _api.path != "/api/v1"
    or _api.username is not None
    or _api.password is not None
    or _api.query
    or _api.fragment
):
    raise ValueError("Report acceptance may contact only the owned Local API")


class Journey(AccountJourney):
    def api(self, method, path, body=None):
        return self.sdk(
            "if(!user)throw Error('No local user');"
            "const r=await fetch(arg.base+'/'+arg.path,{method:arg.method,"
            "headers:{Authorization:'Bearer '+await user.getIdToken(),"
            "'Content-Type':'application/json'},"
            "...(arg.body===null?{}:{body:JSON.stringify(arg.body)})});"
            "return {status:r.status,data:await r.json()};",
            {"base": API_BASE, "method": method, "path": path, "body": body},
        )


def open_point(c, area, point_name="Room A virtual meter"):
    c.nav(area)
    c.page.mouse.move(
        c.page.viewport_size["width"] * 0.8, c.page.viewport_size["height"] * 0.7
    )
    c.page.mouse.wheel(0, 650)
    c.page.wait_for_timeout(300)
    # Native Flutter dropdown semantics, not a synthetic DOM application.
    target = c.page.get_by_role("button", name=re.compile("Select property"))
    target.wait_for(timeout=20000)
    target.click()
    c.text("FYP synthetic home").click(timeout=10000)
    c.page.mouse.wheel(0, 700)
    c.page.wait_for_timeout(300)
    c.page.get_by_role("button", name=re.compile(re.escape(point_name))).click(
        timeout=10000
    )


def scroll_to(c, target):
    for _ in range(10):
        if target.count() and target.is_visible():
            target.scroll_into_view_if_needed(timeout=3000)
            return
        c.page.mouse.move(
            c.page.viewport_size["width"] * 0.8, c.page.viewport_size["height"] * 0.7
        )
        c.page.mouse.wheel(0, 450)
        c.page.wait_for_timeout(200)
    target.wait_for(timeout=3000)


def wait_semantic_text(c, text):
    # Existing live UI polls10s. Keep the assertion, allow two poll cycles plus margin.
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if text in c.page.locator("body").aria_snapshot():
            return
        c.page.wait_for_timeout(200)
    raise AssertionError("Actual rendered UI did not expose expected text: " + text)


def main():
    private_path = OUT / "demo" / "private-synthetic-logins.json"
    assert private_path.resolve().is_relative_to(Path("/tmp"))
    private = json.loads(private_path.read_text())
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/lib/chromium/chromium",
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        for label, role, width in [("owner", "OWNER", 1440), ("tenant", "TENANT", 390)]:
            c = Journey(
                browser, "fyp-" + label, role, viewport={"width": width, "height": 1000}
            )
            c.email, c.password, c.uid = (
                private[label][key] for key in ("email", "password", "uid")
            )
            SECRETS.extend([c.password, private[label]["token"]])
            try:
                c.new_page()
                c.stage = "real-SDK-login"
                c.login(c.password)
                c.dashboard()
                assert c.identity()["uid"] == c.uid
                c.record("actual_SDK_login_and_role_dashboard", role=role, width=width)
                c.stage = "reports"
                open_point(c, "Reports")
                c.text("Usage & cost evidence").wait_for(timeout=20000)
                c.text("Today").click()
                c.page.wait_for_timeout(800)
                c.text("7 days").click()
                c.page.wait_for_timeout(800)
                c.text("Month").click()
                c.page.wait_for_timeout(800)
                c.shot("monthly-trend")
                amount = c.page.get_by_role(
                    "heading", name=re.compile(r"Estimated observed subtotal: RM0\.01")
                )
                amount.scroll_into_view_if_needed(timeout=10000)
                amount.wait_for()
                c.shot("actual-cost")
                assert (
                    c.api(
                        "GET",
                        "monitoring-points/"
                        + private["resources"]["point_id"]
                        + "/billing/preview",
                    )["data"]["observed_kwh"]
                    == "0.027000000"
                )
                c.record("actual_per_point_Today_7day_month_and_partial_cost")
                c.stage = "alerts"
                open_point(c, "Alert rules")
                c.text("Rules & detection history").wait_for(timeout=20000)
                if role == "OWNER":
                    previous_revision = c.api(
                        "GET",
                        "monitoring-points/"
                        + private["resources"]["point_id"]
                        + "/alert-rules",
                    )["data"]["version"]
                    c.fill("HIGH_POWER threshold (W)", "550")
                    c.click("Save point rules")
                    c.text(f"Point rules · revision {previous_revision + 1}").wait_for(
                        timeout=15000
                    )
                    c.record("Owner_real_rule_edit_CAS", revision=previous_revision + 1)
                else:
                    assert (
                        c.page.get_by_role(
                            "button", name="Save point rules", exact=True
                        ).count()
                        == 0
                    )
                    assert c.page.get_by_role("textbox").count() == 0
                    c.record("Tenant_no_configuration_controls")
                c.click("Evaluate accepted evidence")
                scroll_to(
                    c,
                    c.page.get_by_role("banner", name=re.compile("^Alert history")).or_(
                        c.page.get_by_role("heading", name=re.compile("^Alert history"))
                    ),
                )
                c.shot("history")
                data = c.api(
                    "GET",
                    "monitoring-points/" + private["resources"]["point_id"] + "/alerts",
                )
                assert data["status"] == 200
                assert {"HIGH_POWER", "POWER_INCREASE", "SUSTAINED_HIGH"} <= {
                    e["rule"] for e in data["data"]["items"]
                }
                denied = c.api(
                    "GET",
                    "monitoring-points/"
                    + private["resources"]["hidden_point_id"]
                    + "/alerts",
                )
                assert denied["status"] == (200 if role == "OWNER" else 404)
                c.record("real_scoped_rule_history_and_private_point_boundary")
                c.stage = "stale-monitoring"
                open_point(c, "Monitoring")
                live = c.api(
                    "GET",
                    "monitoring-points/" + private["resources"]["point_id"] + "/live",
                )
                # Faster cold setup may finish before the real120s freshness TTL.
                # Observe actual passage of time, never backdate readings/fake a clock.
                stale_deadline = time.monotonic() + 150
                while live["status"] == 200 and live["data"]["freshness"] != "STALE":
                    if time.monotonic() > stale_deadline:
                        break
                    c.page.wait_for_timeout(5000)
                    live = c.api(
                        "GET",
                        "monitoring-points/"
                        + private["resources"]["point_id"]
                        + "/live",
                    )
                assert live["status"] == 200 and live["data"]["freshness"] == "STALE"
                assert (
                    live["data"]["age_seconds"] > 120
                    and live["data"]["supply_state"] == "UNKNOWN"
                )
                wait_semantic_text(c, "Reporting: STALE · Quality: ACCEPTED")
                c.shot("actual-stale-no-supply-inference")
                c.record(
                    "actual_elapsed_stale_reading_supply_UNKNOWN",
                    age_seconds=live["data"]["age_seconds"],
                )
                if role == "OWNER":
                    c.stage = "quarantined-monitoring"
                    open_point(c, "Monitoring", "Quality scenario virtual meter")
                    scenario = json.loads(
                        (OUT / "simulator-scenarios.json").read_text()
                    )
                    quality_deadline = time.monotonic() + 150
                    while True:
                        quality = c.api(
                            "GET", "monitoring-points/" + scenario["point_id"] + "/live"
                        )
                        assert (
                            quality["status"] == 200
                            and quality["data"]["quality"] == "QUARANTINED"
                        )
                        if (
                            quality["data"]["freshness"] == "STALE"
                            or time.monotonic() > quality_deadline
                        ):
                            break
                        c.page.wait_for_timeout(5000)
                    c.text("Reporting: STALE · Quality: QUARANTINED").wait_for(
                        timeout=15000
                    )
                    c.shot("actual-counter-quarantine")
                    c.record("actual_counter_quarantine_presentation")
                else:
                    c.stage = "revoked-report"
                    open_point(c, "Reports")
                    c.text("Usage & cost evidence").wait_for(timeout=15000)
                    response = httpx.post(
                        API_BASE
                        + "/tenancies/"
                        + private["resources"]["tenancy_id"]
                        + "/end",
                        headers={
                            "Authorization": "Bearer " + private["owner"]["token"]
                        },
                        json={
                            "expected_version": 1,
                            "reason": "Synthetic browser revocation acceptance",
                        },
                        timeout=20,
                    )
                    assert response.status_code == 200
                    c.click("Refresh report")
                    c.text("Access changed").wait_for(timeout=15000)
                    assert (
                        c.page.get_by_role(
                            "heading", name=re.compile("Monthly estimated cost")
                        ).count()
                        == 0
                    )
                    c.shot("protected-scope-cleared")
                    c.record(
                        "same_token_revocation_clears_real_report_and_nested_routes"
                    )
                assert not c.errors and not c.external
                c.signout()
                c.record("actual_SDK_logout_clears_identity")
                c.save("PASS")
                results.append({"role": role, "width": width, "status": "PASS"})
            except Exception as e:
                c.errors.append({"stage": c.stage, "message": safe(e)})
                c.save("FAIL", e)
                c.shot("failure")
                (OUT / (c.name + "-failure-aria.txt")).write_text(
                    safe(c.page.locator("body").aria_snapshot())
                )
                raise
            finally:
                c.ctx.close()
        (OUT / "fyp-browser-summary.json").write_text(
            json.dumps(results, indent=2) + "\n"
        )
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

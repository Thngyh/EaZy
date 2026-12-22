"""Actual Flutter, Firebase Web SDK and local API acceptance for advisory/inbox UI."""

import json
import re
import sys
import time
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "scripts"))
    from account_web_acceptance import OUT, SECRETS, Journey, safe
    from playwright.sync_api import sync_playwright

    private = json.loads((OUT / "demo/private-synthetic-logins.json").read_text())
    resources = json.loads((OUT / "pilot-resources.json").read_text())
    clean, unusual = resources["analysis_point_id"], resources["anomaly_point_id"]

    class AnalysisJourney(Journey):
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

    def move(c, distance):
        c.page.mouse.move(
            c.page.viewport_size["width"] * 0.8, c.page.viewport_size["height"] * 0.75
        )
        c.page.mouse.wheel(0, distance)
        c.page.wait_for_timeout(150)

    def seek(c, label, button=False):
        for direction in [1, -1, 1]:
            for _ in range(12):
                target = (
                    c.page.get_by_role("button", name=label, exact=True)
                    if button
                    else c.page.get_by_text(label, exact=False).or_(
                        c.page.get_by_label(label, exact=False)
                    )
                )
                if target.count():
                    box = target.first.bounding_box()
                    if box and 100 < box["y"] < c.page.viewport_size["height"] - 100:
                        return target.first
                move(c, 350 * direction)
        raise AssertionError("Actual rendered label/control missing: " + label)

    def click(c, label):
        seek(c, label, button=True).click(timeout=5000)
        c.page.wait_for_timeout(180)

    def open_point(c, area, name):
        c.nav(area)
        for _ in range(10):
            target = c.page.get_by_role("button", name=re.compile("Select property"))
            if target.count():
                target.first.click(timeout=5000)
                break
            move(c, 250)
        else:
            raise AssertionError("Actual authorized property selector missing")
        c.text("FYP synthetic pilot home").click(timeout=5000)
        for _ in range(10):
            target = c.page.get_by_role("button", name=re.compile(re.escape(name)))
            if target.count():
                try:
                    target.first.click(timeout=1000)
                    return
                except Exception:
                    pass
            move(c, 300)
        raise AssertionError("Actual authorized point selector missing")

    cases = []
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/lib/chromium/chromium",
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        try:
            for label, role, width in [("owner", "OWNER", 1440), ("tenant", "TENANT", 390)]:
                c = AnalysisJourney(
                    browser, "analysis-" + label, role, viewport={"width": width, "height": 1000}
                )
                cases.append(c)
                c.email, c.password, c.uid = [
                    private[label][key] for key in ("email", "password", "uid")
                ]
                SECRETS.extend([c.password, private[label]["token"]])
                c.new_page()
                c.stage = "actual-sdk-authorized-analysis"
                c.login(c.password)
                c.dashboard()
                assert c.identity()["role"] == role
                open_point(c, "Energy insights", "Controlled history demonstration")
                seek(c, "Trained ridge regression")
                seek(c, "SIMULATION · Test data")
                forecast = c.api("GET", f"monitoring-points/{clean}/analysis")
                assert forecast["status"] == 200
                value = forecast["data"]
                assert value["prediction"]["selected_method"] == "RIDGE_REGRESSION"
                assert value["non_posting"] is True and value["advisory_only"] is True
                assert value["dataset"]["coverage"] == "PARTIAL_UNVERIFIED_NOT_TOTAL_USAGE"
                seek(c, value["prediction"]["next_day_observed_kwh"] + " kWh")
                c.shot("real-learned-model-partial-synthetic-input")
                c.record(
                    "genuine_SDK_API_and_UI_learned_model_with_correct_partial_provenance",
                    role=role,
                    width=width,
                )
                assert value["insight_method"] == "OBSERVED_PARTIAL_WEEK_COMPARISON_V1"
                assert any("The final seven days contain" in text for text in value["insights"])
                seek(c, "The final seven days contain")
                c.shot("grounded-partial-week-insight")
                c.record(
                    "actual_scoped_observed_week_comparison_not_generic_or_complete_household_claim"
                )
                c.stage = "insufficient-history-not-zero"
                open_point(c, "Energy insights", "Room B synthetic pilot")
                seek(c, "Not enough comparable history")
                empty = c.api("GET", f"monitoring-points/{resources['point_id']}/analysis")
                assert empty["status"] == 200 and empty["data"]["prediction"] is None
                c.shot("genuine-insufficient-pilot-history")
                c.record("actual_sparse_pilot_history_has_no_invented_forecast_or_zero")
                c.stage = "immutable-evaluation-and-statistical-history"
                open_point(c, "Energy insights", "Statistical anomaly demonstration")
                seek(c, "Statistical anomaly history")
                analysis = c.api("GET", f"monitoring-points/{unusual}/analysis")
                assert analysis["status"] == 200 and len(analysis["data"]["anomalies"]) == 1
                assert analysis["data"]["anomalies"][0]["category"] == "STATISTICAL_ANOMALY"
                seek(c, analysis["data"]["anomalies"][0]["date"])
                click(c, "Save evaluation")
                seek(c, "Saved evaluations")
                history = c.api("GET", f"monitoring-points/{unusual}/analysis/history")
                assert history["status"] == 200 and len(history["data"]["items"]) == 1
                c.record("actual_persisted_evaluation_and_scoped_statistical_history")
                c.stage = "durable-private-inbox-and-mock-delivery"
                open_point(c, "Notifications", "Statistical anomaly demonstration")
                seek(c, "No saved notifications")
                click(c, "Refresh notification history")
                seek(c, "Unusual observed daily usage")
                assert (
                    len(c.api("GET", f"monitoring-points/{unusual}/notifications")["data"]["items"])
                    == 1
                )
                if role == "TENANT":
                    click(c, "Mark read")
                    click(c, "Simulate delivery")
                    seek(c, "Mock receipt recorded · no external delivery")
                c.shot("persisted-notification-not-external-FCM")
                c.record(
                    "actual_notification_persisted_and_presented_mock_only",
                    read_and_mock_delivery=role == "TENANT",
                )
            owner, tenant = cases
            op, tp = [
                c.api("GET", f"monitoring-points/{unusual}/notifications")["data"]["items"][0]
                for c in cases
            ]
            assert op["id"] != tp["id"] and op["read_at"] is None and tp["read_at"] is not None
            assert tp["delivery_status"] == "SIMULATED_DELIVERED" and tp["attempts"] == 1
            for c in cases:
                c.record("per_recipient_read_and_delivery_state_are_independent")
            tenant.stage = "browser-refresh-restores-private-history"
            tenant.page.reload(wait_until="load")
            tenant.semantics()
            tenant.page.get_by_role("button", name="Open your workspace", exact=True).wait_for(
                timeout=20000
            )
            tenant.click("Open your workspace")
            tenant.dashboard()
            assert tenant.identity()["uid"] == tenant.uid
            open_point(tenant, "Notifications", "Statistical anomaly demonstration")
            seek(tenant, "Mock receipt recorded · no external delivery")
            tenant.record("actual_reload_preserves_identity_and_durable_read_mock_state")
            tenant.stage = "same-token-current-tenancy-revocation"
            with tenant.page.expect_response(
                lambda response: (
                    response.url.endswith("/analysis/access") and response.status == 404
                ),
                timeout=35000,
            ):
                ended = owner.api(
                    "POST",
                    "tenancies/" + resources["tenancy_id"] + "/end",
                    {"expected_version": 1, "reason": "Synthetic analysis browser revocation"},
                )
                assert ended["status"] == 200
            deadline = time.monotonic() + 10
            while "Unusual observed daily usage" in tenant.page.locator("body").aria_snapshot():
                if time.monotonic() > deadline:
                    raise AssertionError("Revoked private inbox stayed visible")
                tenant.page.wait_for_timeout(100)
            for suffix in ["analysis", "analysis/history", "notifications"]:
                assert tenant.api("GET", f"monitoring-points/{unusual}/" + suffix)["status"] == 404
            assert tenant.api("GET", "me")["status"] == 200
            tenant.shot("actual404-private-inbox-cleared")
            tenant.record("actual_scope_revocation_clears_inbox_and_denies_same_token_history")
            for c in cases:
                assert not c.errors and not c.external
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
    (OUT / "analysis-browser-summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results))
    return 0 if len(results) == 2 and all(row["status"] == "PASS" for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

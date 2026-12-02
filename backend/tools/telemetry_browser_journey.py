"""Genuine built Flutter/Firebase SDK, no synthetic SDK or response substitution."""

import json
import re
import sys
import time
from pathlib import Path

import httpx


def main() -> int:
    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT / "scripts"))
    from account_web_acceptance import OUT, SECRETS, Journey, safe
    from playwright.sync_api import sync_playwright

    private = json.loads((OUT / "demo/private-synthetic-logins.json").read_text())
    pilot = json.loads((OUT / "pilot-resources.json").read_text())

    class PilotJourney(Journey):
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

    def open_point(c, area, point_name="Room B synthetic pilot"):
        c.nav(area)
        c.page.mouse.move(c.page.viewport_size["width"] * 0.8, c.page.viewport_size["height"] * 0.7)
        c.page.mouse.wheel(0, 500)
        c.page.wait_for_timeout(250)
        c.page.get_by_role("button", name=re.compile("Select property")).click(timeout=15000)
        c.text("FYP synthetic pilot home").click(timeout=10000)
        c.page.mouse.wheel(0, 500)
        c.page.wait_for_timeout(250)
        c.page.get_by_role("button", name=re.compile(re.escape(point_name))).click(timeout=10000)

    def seen(c, text):
        # Existing UI polls every10 seconds. Observe >two cycles and both ends of
        # Flutter's virtualized list; do not shorten product TTLs or fake time.
        deadline = time.monotonic() + 25
        step = 0
        while time.monotonic() < deadline:
            if text in c.page.locator("body").aria_snapshot():
                return
            c.page.mouse.move(
                c.page.viewport_size["width"] * 0.8, c.page.viewport_size["height"] * 0.7
            )
            c.page.mouse.wheel(0, 600 if (step // 5) % 2 == 0 else -600)
            step += 1
            c.page.wait_for_timeout(250)
        raise AssertionError("Rendered Flutter text not found: " + text)

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/lib/chromium/chromium",
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        try:
            for label, role, width in [("owner", "OWNER", 1440), ("tenant", "TENANT", 390)]:
                c = PilotJourney(
                    browser, "pilot-" + label, role, viewport={"width": width, "height": 1000}
                )
                c.email, c.password, c.uid = [
                    private[label][k] for k in ("email", "password", "uid")
                ]
                SECRETS.extend([c.password, private[label]["token"]])
                try:
                    c.new_page()
                    c.stage = "real-sdk-login"
                    c.login(c.password)
                    c.dashboard()
                    assert c.identity()["uid"] == c.uid
                    c.record("actual_SDK_login_and_role_dashboard", role=role, width=width)
                    c.stage = "actual-HTTPS-pilot-monitoring"
                    started = time.monotonic()
                    open_point(c, "Monitoring")
                    seen(c, "SYNTHETIC TEST")
                    seen(c, "Sensor: NO_DATA")
                    seen(c, "not current measurements")
                    c.shot("sensor-status-and-origin")
                    view = c.api("GET", "monitoring-points/" + pilot["point_id"] + "/live")
                    assert view["status"] == 200 and view["data"]["data_origin"] == "SYNTHETIC_TEST"
                    assert (
                        view["data"]["provenance"] == "PZEM_PILOT"
                        and view["data"]["billing_eligible"] is False
                    )
                    assert view["data"]["latest"]["sequence"] == 3
                    assert view["data"]["latest_event"]["sensor_status"] == "NO_DATA"
                    c.record(
                        "real_TLS_ingested_data_visible_in_original_Flutter_UI",
                        seconds_after_navigation=round(time.monotonic() - started, 3),
                    )
                    c.stage = "pilot-reports"
                    open_point(c, "Reports")
                    seen(c, "SYNTHETIC TEST")
                    seen(c, "Pilot usage is excluded from Stage 5A pricing")
                    c.shot("pricing-boundary")
                    c.record("pilot_report_and_simulator_cost_separation")
                    if role == "OWNER":
                        c.stage = "actual-empty-point"
                        open_point(c, "Monitoring", "Owner-only pilot point")
                        seen(c, "No accepted readings")
                        seen(c, "Unknown W")
                        c.shot("no-reading-not-zero")
                        c.record("genuine_empty_measurements_remain_unknown")
                    c.stage = "scope-and-session"
                    hidden = c.api("GET", "monitoring-points/" + pilot["hidden_point_id"] + "/live")
                    assert hidden["status"] == (200 if role == "OWNER" else 404)
                    c.record("actual_current_scope", private_point_status=hidden["status"])
                    c.nav("Overview")
                    c.dashboard()
                    c.signout()
                    c.login(c.password)
                    c.dashboard()
                    assert c.identity()["uid"] == c.uid
                    c.record("logout_login_original_account_and_dashboard")
                    if role == "TENANT":
                        c.stage = "actual-stale-monitoring"
                        open_point(c, "Monitoring")
                        deadline = time.monotonic() + 150
                        while True:
                            current = c.api(
                                "GET", "monitoring-points/" + pilot["point_id"] + "/live"
                            )
                            assert current["status"] == 200
                            if current["data"]["freshness"] == "STALE":
                                break
                            if time.monotonic() > deadline:
                                raise AssertionError(
                                    "Bounded real elapsed-time freshness check timed out"
                                )
                            c.page.wait_for_timeout(5000)
                        seen(c, "Values below are old accepted measurements")
                        c.shot("actual-elapsed-stale")
                        c.record(
                            "genuine_elapsed_time_stale_data_is_not_current",
                            age_seconds=current["data"]["age_seconds"],
                        )
                        c.stage = "actual-revocation"
                        with c.page.expect_response(
                            lambda r: (
                                "/api/v1/monitoring-points/" + pilot["point_id"] + "/live" in r.url
                                and r.status == 404
                            ),
                            timeout=25000,
                        ):
                            revoked = httpx.post(
                                "http://127.0.0.1:18000/api/v1/tenancies/"
                                + pilot["tenancy_id"]
                                + "/end",
                                headers={"Authorization": "Bearer " + private["owner"]["token"]},
                                json={
                                    "expected_version": 1,
                                    "reason": "Synthetic browser scope acceptance",
                                },
                                timeout=20,
                            )
                            assert revoked.status_code == 200
                        seen(c, "Access denied or resource no longer available.")
                        assert "12.4 W" not in c.page.locator("body").aria_snapshot()
                        assert (
                            c.api("GET", "monitoring-points/" + pilot["point_id"] + "/live")[
                                "status"
                            ]
                            == 404
                        )
                        c.shot("polled-data-cleared")
                        c.record("genuine_same_token_revocation_clears_monitoring")
                        c.refresh("after-revocation")
                        c.dashboard()
                        assert (
                            c.api("GET", "monitoring-points/" + pilot["point_id"] + "/live")[
                                "status"
                            ]
                            == 404
                        )
                        c.record("real_refresh_retains_identity_but_not_revoked_access")
                    assert not c.external and not c.errors
                    assert any(
                        e["host"] == "www.gstatic.com" and e["status"] == 200 for e in c.events
                    )
                    c.save("PASS")
                    results.append({"role": role, "width": width, "status": "PASS"})
                except Exception as error:
                    c.shot("failure")
                    c.save("FAIL", safe(error))
                    results.append(
                        {
                            "role": role,
                            "width": width,
                            "status": "FAIL",
                            "stage": c.stage,
                            "error": safe(error),
                        }
                    )
                finally:
                    c.ctx.close()
        finally:
            browser.close()
    (OUT / "browser-summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results))
    return 0 if len(results) == 2 and all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

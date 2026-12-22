"""Genuine app: fixed prepaid presentation + unchanged fresh account journeys.

Credit inputs/30–10 labels are explicit operator fixtures, not financial rules.
Authentication always uses the actual Firebase Web SDK and local emulators.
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
    resources = json.loads((OUT / "pilot-resources.json").read_text())
    point = resources["control_point_id"]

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

    def move(c, distance):
        c.page.mouse.move(
            c.page.viewport_size["width"] * 0.8, c.page.viewport_size["height"] * 0.75
        )
        c.page.mouse.wheel(0, distance)
        c.page.wait_for_timeout(150)

    def seen(c, label):
        for direction in [1, -1, 1]:
            for _ in range(12):
                target = c.page.get_by_text(label, exact=False).or_(
                    c.page.get_by_label(label, exact=False)
                )
                if target.count():
                    box = target.first.bounding_box()
                    if box and 100 < box["y"] < c.page.viewport_size["height"] - 100:
                        return
                move(c, 300 * direction)
        raise AssertionError("Actual rendered fixture label missing: " + label)

    def open_point(c, area):
        c.nav(area)
        c.page.get_by_role("button", name=re.compile("Select property")).click(timeout=10000)
        c.text("FYP synthetic pilot home").click(timeout=5000)
        for _ in range(12):
            target = c.page.get_by_role("button", name=re.compile("Shared fictional prepaid"))
            if target.count():
                try:
                    target.first.click(timeout=1000)
                    return
                except Exception:
                    pass
            move(c, 300)
        raise AssertionError("Scoped prepaid fixture point missing")

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/lib/chromium/chromium",
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        try:
            for label, role, width in [("owner", "OWNER", 1440), ("tenant", "TENANT", 390)]:
                c = LocalJourney(
                    browser,
                    "prepaid-template-" + label,
                    role,
                    viewport={"width": width, "height": 1000},
                )
                try:
                    c.email, c.password, c.uid = [
                        private[label][key] for key in ("email", "password", "uid")
                    ]
                    SECRETS.extend([c.password, private[label]["token"]])
                    c.new_page()
                    c.stage = "fixed-consumption-input-not-financial-rule"
                    c.login(c.password)
                    c.dashboard()
                    open_point(c, "Supply status")
                    seen(c, "RM85.00")
                    view = c.api("GET", f"monitoring-points/{point}/demonstrations/control")
                    assert view["status"] == 200
                    assert view["data"]["fixture_available_sen"] == 8500
                    assert view["data"]["credit_percent"] is None
                    assert view["data"]["physically_confirmed_supply"] == "UNKNOWN"
                    c.shot("explicit-operator-credit-input-no-posting")
                    c.record(
                        "fixed_operator_credit10000_to8500_presented_without_financial_or_denominator_claim"
                    )
                    c.stage = "credit-message-presentations-not-threshold-decisions"
                    open_point(c, "Notifications")
                    for percent in [30, 10]:
                        seen(c, f"Fictional {percent}% low-credit message")
                    notes = c.api("GET", f"monitoring-points/{point}/notifications")
                    assert notes["status"] == 200
                    rows = notes["data"]["items"]
                    assert {row["template_percent_label"] for row in rows} == {30, 10}
                    assert all(
                        row["credit_percent"] is None
                        and row["automated_threshold_evaluated"] is False
                        for row in rows
                    )
                    assert all(row["channel"] == "MOCK_ONLY" for row in rows)
                    c.shot("genuine-UI-static30-and10-presentations")
                    c.record(
                        "actual_UI30_10_template_presentations_no_threshold_evaluation_no_cycle_invented"
                    )
                    assert not c.errors and not c.external
                    c.save("PASS")
                    results.append({"case": c.name, "role": role, "status": "PASS"})
                except Exception as error:
                    c.shot("failure")
                    c.save("FAIL", safe(error))
                    results.append(
                        {"case": c.name, "role": role, "status": "FAIL", "error": safe(error)}
                    )
                finally:
                    c.ctx.close()
            for role, width in [("OWNER", 1440), ("TENANT", 390)]:
                c = LocalJourney(
                    browser,
                    "fresh-final-" + role.lower(),
                    role,
                    viewport={"width": width, "height": 1000},
                )
                try:
                    # Reuse every original assertion: fresh form registration,
                    # immutable intent/reopen, verification, independent worker,
                    # login/dashboard, profile conflict, password change/reset,
                    # genuine SDK token refresh, disconnect/reconnect and deep link.
                    c.normal(reopen=role == "TENANT")
                    c.save("PASS")
                    results.append({"case": c.name, "role": role, "status": "PASS"})
                except Exception as error:
                    try:
                        if c.identity():
                            c.state("failure-before-cleanup")
                        c.shot("failure")
                        (OUT / (c.name + "-failure-aria.txt")).write_text(
                            safe(c.page.locator("body").aria_snapshot()) + "\n"
                        )
                    except Exception:
                        pass
                    c.save("FAIL", safe(error))
                    results.append(
                        {
                            "case": c.name,
                            "role": role,
                            "status": "FAIL",
                            "stage": c.stage,
                            "error": safe(error),
                        }
                    )
                finally:
                    c.ctx.close()
        finally:
            browser.close()
    (OUT / "prepaid-account-browser-summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results))
    return 0 if len(results) == 4 and all(row["status"] == "PASS" for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

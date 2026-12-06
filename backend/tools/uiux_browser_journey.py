"""Actual normal Flutter + genuine Firebase SDK, read-only UIUX acceptance.

Fixtures are disposable identities/records in demo emulators. No SDK substitution,
HTTP response injection, real Firebase account, financial posting or device command.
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

    def press(c, button):
        button.click(timeout=10000)
        c.page.wait_for_timeout(180)

    def choose_menu(c, name, width):
        if width < 720 and not c.page.get_by_role("button", name=name, exact=True).count():
            c.page.get_by_role("button", name=re.compile("^Open navigation")).tap(timeout=10000)
            c.page.wait_for_timeout(250)
        target = c.page.get_by_role("button", name=name, exact=True)
        for step in range(24):
            box = target.bounding_box() if target.count() else None
            footer = c.page.get_by_role("button", name="Sign out", exact=True).bounding_box()
            brand = c.page.get_by_role("button", name="EaZy home", exact=True).bounding_box()
            top = brand["y"] + brand["height"] + 4 if brand else 64
            if box and footer and box["y"] >= top and box["y"] + box["height"] <= footer["y"]:
                if width < 720:
                    target.tap(timeout=10000)  # Genuine touch, not only a mobile viewport.
                else:
                    target.click(timeout=10000)
                c.page.wait_for_timeout(250)
                return
            c.page.mouse.move(40 if 720 <= width < 1100 else min(130, width * 0.3), 450)
            direction = -1 if box and box["y"] < top else 1
            if box is None:
                direction = 1 if step < 12 else -1
            c.page.mouse.wheel(0, direction * 350)
            c.page.wait_for_timeout(200)
        raise AssertionError("Menu item not actually reachable: " + name)

    def home(c):
        # A real hover tooltip temporarily changes Flutter's modal semantics.
        # Leave it normally; do not remove it from the application or force a click.
        c.page.mouse.move(c.page.viewport_size["width"] - 4, 170)
        c.page.wait_for_timeout(600)
        logo = c.page.get_by_role("button", name="EaZy home", exact=True)
        assert logo.count() == 1
        box = logo.bounding_box()
        assert box and box["height"] >= 44 and box["y"] < 40
        press(c, logo)
        c.dashboard()

    def open_point(c, width, area="Monitoring"):
        choose_menu(c, area, width)
        c.page.get_by_role("button", name=re.compile("Select property")).click(timeout=15000)
        c.text("FYP synthetic home").click(timeout=10000)
        c.page.get_by_role("button", name=re.compile("^Room A virtual meter")).click(timeout=15000)

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/lib/chromium/chromium",
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        try:
            for role, label in [("OWNER", "owner"), ("TENANT", "tenant")]:
                for width in [320, 390, 768, 1024, 1440]:
                    context = browser.new_context(
                        viewport={"width": width, "height": 844 if width < 720 else 1000},
                        has_touch=width < 720,
                        is_mobile=width < 720,
                    )
                    c = LocalJourney(browser, f"uiux-{label}-{width}", role, context=context)
                    c.email, c.password, c.uid = [
                        private[label][key] for key in ("email", "password", "uid")
                    ]
                    SECRETS.extend([c.password, private[label]["token"]])
                    try:
                        c.new_page()
                        c.login(c.password)
                        c.dashboard()
                        c.record("genuine_SDK_login_role_guarded_dashboard", width=width)
                        c.stage = "menu-ink-touch-mouse-keyboard"
                        choose_menu(c, "Help & about", width)
                        if width < 720:
                            c.page.get_by_role("button", name=re.compile("^Open navigation")).tap(
                                timeout=10000
                            )
                            c.page.wait_for_timeout(250)
                        target = c.page.get_by_role("button", name="Help & about", exact=True)
                        box = target.bounding_box()
                        footer = c.page.get_by_role("button", name="Sign out", exact=True)
                        before = footer.bounding_box()
                        assert box and before
                        c.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                        c.page.mouse.wheel(0, -1600)
                        c.page.wait_for_timeout(400)
                        c.page.keyboard.press("Tab")
                        c.page.wait_for_timeout(150)
                        after = footer.bounding_box()
                        assert after and abs(before["y"] - after["y"]) <= 1
                        c.shot("scrolling-ink-separated-from-fixed-footer")
                        c.record("real_menu_scroll_hover_touch_selection_keyboard_footer_fixed")
                        if width < 720:
                            c.page.keyboard.press("Escape")
                            c.page.wait_for_timeout(400)
                        c.stage = "guarded-global-brand"
                        home(c)
                        c.shot("single-fixed-brand-and-role-home")
                        c.record("single_semantic_logo_returns_current_role_home")
                        c.stage = "property-deletion-review"
                        choose_menu(c, "Properties", width)
                        c.page.get_by_role(
                            "button", name=re.compile("^FYP synthetic home(?: |$)")
                        ).click(timeout=15000)
                        c.text("Property workspace").wait_for(timeout=15000)
                        if role == "OWNER":
                            before_property = c.api(
                                "GET", "properties/" + private["resources"]["property_id"]
                            )
                            c.click("Edit property")
                            c.click("Delete property")
                            c.text("Delete property?").wait_for(timeout=10000)
                            c.text(
                                'Check deletion restrictions for "FYP synthetic home"? '
                                "Nothing will be removed."
                            ).wait_for(timeout=10000)
                            # Cancel is a no-op; independently confirm the read-only review.
                            press(c, c.page.get_by_role("button", name="Cancel", exact=True).last)
                            assert not any(
                                e.get("path", "").endswith("deletion-status") for e in c.events
                            )
                            c.click("Delete property")
                            c.click("Confirm")
                            c.text("Property deletion unavailable").wait_for(timeout=15000)
                            c.text("Rooms: Present").wait_for(timeout=15000)
                            c.text("Audit history: Present").wait_for(timeout=15000)
                            c.shot("owner-retention-blocked-no-cascade")
                            after_property = c.api(
                                "GET", "properties/" + private["resources"]["property_id"]
                            )
                            assert before_property == after_property
                            assert not any(e.get("method") == "DELETE" for e in c.events)
                            c.click("Close")
                            c.click("Cancel")
                            c.record(
                                "named_delete_confirmation_cancel_no_request_then_Owner_scoped_read_only_restrictions"
                            )
                        else:
                            assert not c.text("Edit property").count()
                            assert not c.text("Delete property").count()
                            denied = c.api(
                                "GET",
                                "properties/"
                                + private["resources"]["property_id"]
                                + "/deletion-status",
                            )
                            assert denied["status"] == 403
                            c.record("Tenant_has_no_delete_action_and_backend_denies_same_request")
                        home(c)
                        c.stage = "readings-date-and-unknown"
                        open_point(c, width)
                        c.page.wait_for_timeout(500)
                        snapshot = c.page.locator("body").aria_snapshot()
                        assert "Connection: Unknown" in snapshot
                        assert "UNKNOW" not in snapshot and "Asia/Kuala_Lumpur" not in snapshot
                        assert re.search(r"\b\d{2}:\d{2} \d{2}/\d{2}/\d{4}\b", snapshot)
                        c.shot("MYT-short-date-and-canonical-Unknown")
                        # Touch overscroll on the real application; structural/clamp bounds are
                        # additionally asserted in permanent Flutter platform widget tests.
                        c.page.mouse.move(width * 0.8, 600)
                        c.page.mouse.wheel(0, 5000)
                        c.page.wait_for_timeout(300)
                        if width < 720:
                            touch = c.ctx.new_cdp_session(c.page)
                            touch.send(
                                "Input.dispatchTouchEvent",
                                {
                                    "type": "touchStart",
                                    "touchPoints": [{"x": width * 0.8, "y": 700}],
                                },
                            )
                            touch.send(
                                "Input.dispatchTouchEvent",
                                {
                                    "type": "touchMove",
                                    "touchPoints": [{"x": width * 0.8, "y": 200}],
                                },
                            )
                            c.page.wait_for_timeout(150)
                            c.shot("real-touch-overscroll-boundary")
                            touch.send(
                                "Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}
                            )
                            touch.detach()
                        c.shot("real-scroll-boundary")
                        c.record("actual_readings_no_timezone_noise_Unknown_not_zero_and_scrolling")
                        home(c)
                        if role == "TENANT" and width == 390:
                            c.stage = "report-cost-date-presentation"
                            open_point(c, width, "Reports")
                            c.text("Usage & cost evidence").wait_for(timeout=15000)
                            c.page.mouse.move(width * 0.8, 600)
                            c.page.mouse.wheel(0, 650)
                            c.page.wait_for_timeout(300)
                            c.shot("partial-cost-after-short-date-policy")
                            home(c)
                        c.stage = "English-only-account"
                        choose_menu(c, "Account", width)
                        c.page.wait_for_timeout(300)
                        snapshot = c.page.locator("body").aria_snapshot()
                        assert (
                            "Interface language" not in snapshot
                            and "additional languages" not in snapshot
                        )
                        c.shot("no-language-selector")
                        home(c)
                        assert not c.errors and not c.external
                        assert any(
                            e.get("host") == "www.gstatic.com" and e.get("status") == 200
                            for e in c.events
                        )
                        c.record("English_only_account_and_final_guarded_home_no_page_errors")
                        c.save("PASS")
                        results.append(
                            {"role": role, "width": width, "touch": width < 720, "status": "PASS"}
                        )
                    except Exception as error:
                        c.save("FAIL", error)
                        c.shot("failure")
                        (OUT / (c.name + "-failure-aria.txt")).write_text(
                            safe(c.page.locator("body").aria_snapshot())
                        )
                        raise
                    finally:
                        c.ctx.close()
        finally:
            browser.close()
    (OUT / "uiux-browser-summary.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

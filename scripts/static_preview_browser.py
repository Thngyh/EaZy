"""Genuine release Chromium acceptance. Only a loopback static server; no API/SDK fixtures.

Requires existing Playwright + sandboxed Chromium CDP on 127.0.0.1:9223.
python scripts/static_preview_browser.py apps/flutter/build/preview /tmp/preview-evidence
The server is temporary and binds loopback only. Nothing is uploaded or deployed.
"""

import argparse
import functools
import json
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


class Journey:
    def __init__(self, browser, url, output, width):
        self.output, self.width = output, width
        self.results, self.requests, self.errors, self.external, self.warnings = (
            [],
            [],
            [],
            [],
            [],
        )
        self.stage = "startup"
        self.context = browser.new_context(
            viewport={"width": width, "height": 1000 if width > 700 else 844}
        )
        self.context.route("**/*", self.route)
        self.page = self.context.new_page()
        self.page.on(
            "request",
            lambda r: self.requests.append(
                {
                    "url": r.url,
                    "method": r.method,
                    "type": r.resource_type,
                    "stage": self.stage,
                }
            ),
        )
        self.page.on("console", self.console)
        self.page.on(
            "pageerror",
            lambda e: self.errors.append({"stage": self.stage, "error": str(e)}),
        )
        self.page.on(
            "response",
            lambda r: (
                self.errors.append(
                    {"stage": self.stage, "status": r.status, "url": r.url}
                )
                if r.status >= 400
                else None
            ),
        )
        self.origin = url
        self.page.goto(url, wait_until="networkidle")
        self.semantics()
        self.wait_text("Explore EaZy")

    def route(self, route):
        parsed = urlsplit(route.request.url)
        if f"{parsed.scheme}://{parsed.netloc}" != self.origin:
            self.external.append(route.request.url)
            route.abort()
        else:
            route.continue_()

    def console(self, message):
        if message.type == "error":
            self.errors.append({"stage": self.stage, "error": message.text})
        elif message.type == "warning":
            self.warnings.append(message.text)

    def semantics(self):
        target = self.page.locator("flt-semantics-placeholder")
        if target.count():
            target.evaluate("(element) => element.click()")
        self.page.wait_for_timeout(300)

    def snapshot(self):
        return self.page.locator("body").aria_snapshot()

    def wait_text(self, text):
        for _ in range(60):
            if text in self.snapshot():
                return
            self.page.wait_for_timeout(100)
        raise AssertionError(f"Missing rendered text at {self.stage}: {text}")

    def button(self, label):
        return self.page.get_by_role("button", name=label, exact=True)

    def scroll_to(self, target, menu=False):
        x = 150 if menu else self.width * 0.8
        y = 580 if menu else 680
        self.page.mouse.move(x, min(y, self.page.viewport_size["height"] - 100))
        for _ in range(20):
            if target.count():
                box = target.first.bounding_box()
                if (
                    box
                    and box["y"] >= 110
                    and box["y"] + box["height"]
                    < self.page.viewport_size["height"] - 40
                ):
                    return
            self.page.mouse.wheel(0, 240)
            self.page.wait_for_timeout(100)
        raise AssertionError(f"Could not reach {target} at {self.stage}")

    def top(self):
        self.page.mouse.move(self.width * 0.8, self.page.viewport_size["height"] * 0.7)
        self.page.mouse.wheel(0, -20000)
        self.page.wait_for_timeout(250)

    def scroll_text(self, text):
        for _ in range(35):
            if text in self.snapshot():
                return
            self.page.mouse.move(
                self.width * 0.8, self.page.viewport_size["height"] * 0.7
            )
            self.page.mouse.wheel(0, 240)
            self.page.wait_for_timeout(100)
        raise AssertionError(f"Could not scroll to {text} at {self.stage}")

    def click(self, label):
        target = self.button(label)
        self.scroll_to(target)
        target.click()
        self.page.wait_for_timeout(250)

    def persona(self, label):
        self.stage = "persona-" + label
        self.button("Demo " + label).click()
        self.page.wait_for_timeout(350)
        self.wait_text(
            "Your energy workspace" if label == "Owner" else "Your home, in view"
        )

    def nav(self, label):
        self.stage = "navigation-" + label
        if self.width < 720:
            self.button("Open navigation").click()
            self.page.wait_for_timeout(300)
        self.page.mouse.move(150 if self.width >= 1100 or self.width < 720 else 40, 450)
        self.page.mouse.wheel(0, -2500)
        self.page.wait_for_timeout(150)
        target = self.button(label)
        self.scroll_to(target, menu=True)
        target.click()
        self.page.wait_for_timeout(350)
        self.wait_text("DEMO MODE — SIMULATED DATA")
        self.record("navigation " + label)

    def point(self, area):
        self.nav(area)
        target = self.page.get_by_role("button", name=re.compile("Select property"))
        self.scroll_to(target)
        target.click()
        self.page.get_by_role(
            "menuitem", name="Demo Sunrise Residence", exact=True
        ).click()
        self.page.wait_for_timeout(250)
        target = self.page.get_by_role("button", name=re.compile("^Room A demo meter"))
        self.scroll_to(target)
        target.click()
        self.page.wait_for_timeout(350)

    def scenario(self, name):
        self.stage = "scenario-" + name
        self.page.get_by_role("button", name=re.compile("^Scenario:")).click()
        self.page.get_by_role("menuitem", name="Scenario: " + name, exact=True).click()
        self.page.wait_for_timeout(350)
        self.record("scenario " + name)

    def record(self, name):
        assert not self.external, self.external
        assert not self.errors, self.errors
        self.results.append({"test": name, "result": "PASS", "width": self.width})

    def shot(self, name):
        self.page.screenshot(path=str(self.output / f"{self.width}-{name}.png"))
        (self.output / f"{self.width}-{name}.txt").write_text(self.snapshot())

    def finish(self):
        self.stage = "network-isolation"
        self.page.wait_for_timeout(1500)
        state = self.page.evaluate("""async () => ({
          firebaseGlobal: typeof window.firebase !== 'undefined',
          firebaseBridge: typeof window.eazyPrepareLocalFirebase !== 'undefined',
          serviceWorkers: (await navigator.serviceWorker.getRegistrations()).length,
          localStorageKeys: Object.keys(localStorage),
          sessionStorageKeys: Object.keys(sessionStorage),
          indexedDBs: typeof indexedDB.databases === 'function' ? (await indexedDB.databases()).map(d => d.name) : []
        })""")
        assert state == {
            "firebaseGlobal": False,
            "firebaseBridge": False,
            "serviceWorkers": 0,
            "localStorageKeys": [],
            "sessionStorageKeys": [],
            "indexedDBs": [],
        }, state
        assert all(
            r["method"] == "GET"
            and "/api/" not in r["url"]
            and "firebase" not in r["url"].lower()
            for r in self.requests
        ), self.requests
        self.record(
            "no external/API/Firebase requests; no account storage or background service worker"
        )
        self.context.close()
        return {
            "width": self.width,
            "results": self.results,
            "requests": self.requests,
            "errors": self.errors,
            "external_attempts": self.external,
            "warnings": sorted(set(self.warnings)),
            "storage": state,
        }


def exercise(c):
    c.shot("chooser")
    for persona in ("Owner", "Tenant"):
        c.persona(persona)
        c.shot(persona.lower() + "-overview")
        labels = [
            "Overview",
            "Properties",
            "Monitoring",
            "Pricing",
            "Finance",
            "Reports",
            "Energy insights",
            "Supply status",
            "Alert rules",
            "Notifications",
            "Account",
            "Help & about",
        ]
        labels.insert(4, "Devices") if persona == "Owner" else labels.extend(
            ["My tenancies", "Join property", "Auto Transfer"]
        )
        for label in labels:
            c.nav(label)
            if label == "Finance":
                c.wait_text("No wallet balance")
                assert c.page.get_by_role("textbox").count() == 0
                assert c.button("Request top-up").is_disabled()
                assert c.button("Transfer credit").is_disabled()
            elif label == "Account":
                c.wait_text("Demo persona information")
                assert c.page.get_by_role("textbox").count() == 0
            elif label == "Devices":
                c.wait_text("LOCAL_TEST_ONLY")
                assert all(item.is_disabled() for item in c.button("Rename").all())
        for area, expected in [
            ("Monitoring", "Electricity monitoring"),
            ("Pricing", "Pricing & cost preview"),
            ("Reports", "Usage & cost evidence"),
            ("Alert rules", "Rules & detection history"),
        ]:
            c.point(area)
            c.wait_text(expected)
            if area == "Reports":
                for period in ("Today", "7 days", "Month"):
                    c.top()
                    c.click(period)
                    c.scroll_text("PARTIAL")
                    c.record(persona + " report " + period)
                c.scroll_text("Estimated observed subtotal:")
                c.shot(persona.lower() + "-reports")
            elif area == "Monitoring":
                c.wait_text("720")
                c.wait_text("SIMULATION")
                c.shot(persona.lower() + "-monitoring")
            elif area == "Pricing":
                c.wait_text("0.50")
                assert c.button("Save schedule").count() == 0
                c.shot(persona.lower() + "-cost")
            else:
                c.scroll_text("STALE_REPORTING")
                c.scroll_text("Alert history")
                assert c.button("Save point rules").count() == 0
                c.shot(persona.lower() + "-alerts")
            c.record(persona + " scoped " + area)
        # Actual browser refresh discards tab memory; no saved login/persona.
        c.stage = "refresh-" + persona
        c.page.reload(wait_until="networkidle")
        c.semantics()
        c.wait_text("Explore EaZy")
        c.record(persona + " refresh returns to public persona selector")
    c.persona("Owner")
    for scenario in ("abnormal", "stale"):
        c.scenario(scenario)
        c.point("Monitoring")
        c.wait_text("4800" if scenario == "abnormal" else "STALE")
        c.shot(scenario + "-monitoring")
        c.point("Alert rules")
        c.scroll_text("HIGH_POWER" if scenario == "abnormal" else "STALE_REPORTING")
        c.scroll_text("Alert history")
        c.shot(scenario + "-alerts")
        c.record("simulated " + scenario + " readings and history")
    c.scenario("empty")
    c.wait_text("Owned properties 0")
    c.nav("Reports")
    c.wait_text("No properties are currently authorized")
    c.shot("empty-reports")
    c.record("empty fixtures remain unknown, no invented zero reading/cost")
    c.scenario("normal")
    c.nav("Properties")
    c.click("Create property")
    c.page.get_by_role("textbox", name="Name", exact=True).fill(
        "Browser synthetic home"
    )
    c.click("Save")
    c.wait_text("Browser synthetic home")
    c.record("ephemeral property create uses existing production form")
    c.page.reload(wait_until="networkidle")
    c.semantics()
    c.persona("Owner")
    assert "Browser synthetic home" not in c.snapshot()
    c.record("refresh clears ephemeral edits")
    c.nav("Properties")
    c.page.get_by_role("button", name=re.compile("^Demo Sunrise Residence")).click()
    c.wait_text("Units")
    c.shot("property-rooms")
    # All hardware operations must be absent from the shared property UI.
    assert c.button("Assign / replace device").count() == 0
    assert c.button("Unassign device").count() == 0
    c.record("property/room/point display; no device mutation controls")
    c.nav("Help & about")
    c.wait_text("This public walkthrough")
    c.record("help states public demo and no real accounts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    headers = [
        line.strip().split(": ", 1)
        for line in (args.artifact / "_headers").read_text().splitlines()[1:]
    ]

    class Handler(SimpleHTTPRequestHandler):
        def end_headers(self):
            for key, value in headers:
                self.send_header(key, value)
            super().end_headers()

        def log_message(self, *unused):
            pass

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        functools.partial(Handler, directory=str(args.artifact.resolve())),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    report = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
            for width in (1440, 390):
                c = Journey(
                    browser,
                    f"http://127.0.0.1:{server.server_port}",
                    args.output,
                    width,
                )
                try:
                    exercise(c)
                    report.append(c.finish())
                except Exception as exc:
                    c.shot("FAILURE")
                    c.context.close()
                    report.append(
                        {
                            "width": width,
                            "failed_stage": c.stage,
                            "failure": str(exc),
                            "results": c.results,
                            "requests": c.requests,
                            "errors": c.errors,
                            "external_attempts": c.external,
                        }
                    )
                    raise
    finally:
        (args.output / "browser-results.json").write_text(
            json.dumps(report, indent=2) + "\n"
        )
        server.shutdown()
        server.server_close()
    print(
        json.dumps(
            {
                "result": "PASS",
                "viewports": len(report),
                "cases": sum(len(r["results"]) for r in report),
                "external_attempts": 0,
                "browser_errors": 0,
            }
        )
    )


if __name__ == "__main__":
    main()

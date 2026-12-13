"""Actual normal Flutter/Firebase SDK, no response fixtures or security bypass."""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from account_web_acceptance import OUT, SECRETS, Journey, safe  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402


class V2Journey(Journey):
    def new_page(self):
        self.page = self.ctx.new_page()
        self.page.on("response", self.on_response)
        self.page.on("pageerror", lambda error: self.errors.append({"message": safe(error)}))
        self.page.goto("http://127.0.0.1:8145", wait_until="load")
        self.semantics()
        return self.page

    def refresh(self, label):
        self.stage = "refresh-" + label
        self.page.reload(wait_until="load")
        self.semantics()
        self.page.wait_for_timeout(500)
        assert self.identity()["uid"] == self.uid

    def dashboard(self):
        self.page.get_by_role(
            "heading",
            name="Your electricity, at a glance" if self.role == "OWNER" else "Join your Property",
            exact=True,
        ).wait_for(timeout=25000)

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

    def button(self, label):
        pattern = re.compile(
            "^"
            + re.escape(label)
            + (
                r"\s+Tab [123] of 3$"
                if label in {"Home", "Properties", "Usage", "Account"}
                else r"(?:\s|$)"
            )
        )
        target = (
            self.page.get_by_role("button", name=pattern)
            .or_(self.page.get_by_role("tab", name=pattern))
            .or_(self.page.get_by_label(pattern))
            .or_(self.page.get_by_text(pattern))
        )
        for direction in [1, -1, 1]:
            for _ in range(9):
                if target.count():
                    try:
                        target.first.click(timeout=600)
                        self.page.wait_for_timeout(250)
                        return
                    except Exception:
                        pass
                self.page.mouse.move(
                    self.page.viewport_size["width"] * 0.8, self.page.viewport_size["height"] * 0.6
                )
                self.page.mouse.wheel(0, 280 * direction)
                self.page.wait_for_timeout(100)
        diagnostics = self.page.locator("flt-semantics").evaluate_all(
            "nodes => nodes.map(n => ({role:n.getAttribute('role'),"
            "label:n.getAttribute('aria-label'),text:n.textContent?.slice(0,200)}))"
        )
        (OUT / (self.name + "-private-semantics.json")).write_text(safe(json.dumps(diagnostics)))
        raise AssertionError("Actual UI control not reachable: " + label)

    def fill(self, label, value):
        # Current fixed header+page bar end at120px; the first Join field starts
        # at136px. The old harness's150px minimum wrongly rejected a visible field.
        field = self.page.get_by_role("textbox", name=label, exact=True)
        deadline = time.monotonic() + 12
        height = self.page.viewport_size["height"]
        while True:
            box = field.bounding_box() if field.count() else None
            if box and box["y"] >= 120 and box["y"] + box["height"] <= height - 130:
                break
            if time.monotonic() > deadline:
                raise AssertionError("Input is outside the actual interaction area: " + label)
            self.page.mouse.move(self.page.viewport_size["width"] * 0.75, height * 0.6)
            self.page.mouse.wheel(0, -280 if box and box["y"] < 120 else 280)
            self.page.wait_for_timeout(100)
        field.click(timeout=3000)
        self.page.wait_for_timeout(150)
        self.page.keyboard.press("ControlOrMeta+A")
        self.page.keyboard.type(value, delay=5)
        entered = self.page.evaluate("""() => {
            let node=document.activeElement;
            while(node?.shadowRoot?.activeElement)node=node.shadowRoot.activeElement;
            return typeof node?.value==='string'?node.value:null;
        }""")
        assert entered == value, "Real field focus/value not confirmed: " + label
        self.page.keyboard.press("Tab")
        self.page.wait_for_timeout(150)

    def home(self):
        self.button("EaZy home")

    def signout(self):
        self.button("Account")
        self.button("Log Out")
        self.page.get_by_role("heading", name="Sign in to EaZy", exact=True).wait_for(timeout=15000)
        assert self.identity() is None


def main():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/lib/chromium/chromium",
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
        owner = V2Journey(browser, "v2-owner", "OWNER")
        tenant = V2Journey(browser, "v2-tenant", "TENANT", viewport={"width": 390, "height": 1000})
        try:
            for c in [owner, tenant]:
                c.register()
                c.unverified()
                c.refresh("immutable-registration-intent")
                c.unverified()
                c.verify()
                c.onboarding()
                c.relogin()
                c.record("fresh_account_and_immutable_role_with_independent_claims_worker")
            owner.stage = "property-create"
            owner.button("Add Property")
            owner.fill("Property name", "V2 synthetic rental")
            owner.page.get_by_role("button", name=re.compile("^Billing Mode")).click()
            owner.page.get_by_role("menuitem", name="Prepaid", exact=True).click()
            owner.button("Save Property")
            owner.text("V2 synthetic rental").wait_for(timeout=15000)
            props = owner.api("GET", "properties")["data"]["items"]
            assert len(props) == 1 and props[0]["schema_version"] == 2
            prop = props[0]
            assert (
                owner.api("GET", f"properties/{prop['id']}/point")["data"]["id"]
                == prop["monitoring_point_id"]
            )
            owner.shot("new-property-no-meter-unknown")
            owner.record("actual_UI_Property_creates_single_internal_point_without_wallet_charge")
            # Genuine domain ingestion into Firestore + RTDB, no intercepted response.
            seed = subprocess.run(
                [
                    os.environ["EAZY_TEST_PYTHON"],
                    str(ROOT / "backend/tools/v2_browser_fixture.py"),
                    owner.uid,
                    prop["id"],
                ],
                capture_output=True,
                text=True,
                timeout=45,
            )
            if seed.returncode:
                raise AssertionError(
                    "Synthetic Virtual Meter setup failed: " + safe(seed.stderr[-900:])
                )
            (OUT / "virtual-meter-evidence.json").write_text(seed.stdout)
            owner.home()
            owner.button("Open V2 synthetic rental")
            owner.page.get_by_text(re.compile(r"\b600 W\b")).first.wait_for(timeout=15000)
            owner.shot("actual-virtual-meter-live")
            owner.record("genuine_Firestore_and_RTDB_virtual_meter_consumed_by_actual_UI")
            owner.button("Tenants")
            with owner.page.expect_response(
                lambda r: r.request.method == "POST" and r.url.split("?")[0].endswith("/join-codes")
            ) as created_code:
                owner.button("Create Join Code")
            assert created_code.value.status == 201
            invitation = created_code.value.json()["code"]
            SECRETS.append(invitation)
            owner.page.get_by_role("button", name="Copy Code", exact=True).wait_for(timeout=15000)
            owner.ctx.grant_permissions(
                ["clipboard-read", "clipboard-write"], origin="http://127.0.0.1:8145"
            )
            owner.button("Copy Code")
            assert owner.page.evaluate("navigator.clipboard.readText()") == invitation
            owner.record("UI_created_and_copied_private_invitation_without_granting_access")
            tenant.button("Join Property")
            tenant.fill("Private invitation code", invitation)
            tenant.button("Submit join request")
            tenant.home()
            tenant.text("Waiting for Approval").wait_for(timeout=15000)
            owner.button("Refresh")
            owner.button("Approve")
            tenant.home()
            tenant.text("V2 synthetic rental").wait_for(timeout=20000)
            tenant.record("join_code_requires_Owner_approval_and_recovers_current_Property")
            for c in [owner, tenant]:
                c.home()
                if c.role == "OWNER":
                    c.button("Open V2 synthetic rental")
                c.button("Home Wallet")
                c.shot("shared-home-wallet")
            owner.button("Top Up")
            owner.fill("Amount (MYR)", "20.00")
            owner.button("Confirm Demo Payment")
            owner.text("Success · simulated transaction posted").wait_for(timeout=45000)
            owner.record("Owner_Home_topup_independent_authenticated_worker_exactly_once")
            tenant.button("Account")
            tenant.button("My Wallet")
            tenant.button("Top Up")
            tenant.fill("Amount (MYR)", "10.00")
            tenant.button("Confirm Demo Payment")
            tenant.text("Success · simulated transaction posted").wait_for(timeout=45000)
            tenant.home()
            tenant.button("Account")
            tenant.button("My Wallet")
            tenant.button("Transfer")
            tenant.fill("Amount (MYR)", "2.00")
            tenant.button("Confirm simulated operation")
            tenant.text("Success · simulated transaction posted").wait_for(timeout=15000)
            tenant.record("Tenant_Personal_manual_transfer_without_automatic_debit")
            owner.home()
            owner.button("Open V2 synthetic rental")
            owner.button("Electricity Supply")
            for action in ["Stop", "Restore"]:
                owner.button(action)
                owner.fill("Reason", "Synthetic UI safety check")
                with owner.page.expect_response(
                    lambda r: (
                        r.request.method == "POST"
                        and r.url.split("?")[0].endswith("/supply/actions")
                    )
                ) as supply_action:
                    owner.button("Confirm")
                assert supply_action.value.status == 200
                supply = supply_action.value.json()
                assert supply["owner_stop"] == (action == "Stop")
                assert supply["desired"] == ("OFF" if action == "Stop" else "ON")
                assert supply["available_sen"] == 2200
                assert (
                    supply["physically_confirmed_supply"] == "UNKNOWN"
                    and not supply["physical_control"]
                )
                owner.shot("simulated-" + action.lower())
            owner.record("actual_Owner_Stop_Restore_UI_same_Home_balance_physical_Unknown")
            tenant.home()
            tenant.button("Electricity Supply")
            assert not tenant.page.get_by_role("button", name="Stop", exact=True).count()
            assert not tenant.page.get_by_role("button", name="Restore", exact=True).count()
            tenant.record("Tenant_supply_view_has_no_Owner_actions")

            for c in [owner, tenant]:
                c.home()
                if c.role == "OWNER":
                    c.button("Open V2 synthetic rental")
                c.button("Electricity Usage") if c.role == "OWNER" else c.button("Usage")
                c.text("Electricity Usage").wait_for(timeout=15000)
                c.button("Month")
                c.shot("usage-month")
                c.button("AI Insights")
                c.page.get_by_text(re.compile("More usage history is needed")).first.wait_for(
                    timeout=15000
                )
                c.shot("honest-ai-history-gate")
                c.home()
                c.button("Notifications")
                c.shot("durable-authorized-inbox")
                c.record("Usage_AI_gates_and_unified_inbox_actual_UI")
                c.home()
                c.button("Account")
                c.button("My Profile")
                c.fill("Display name", "Updated " + c.role.title() + " User")
                c.button("Save profile")
                c.text("Profile saved.").wait_for(timeout=15000)
                c.record("profile_management_preserves_role")
                c.home()
                c.button("Account")
                c.button("Settings and Privacy")
                c.button("Password & Security")
                c.button("Send password reset email")
                mail = c.oob("PASSWORD_RESET")
                updated = "Reset-" + uuid4().hex + "9z"
                SECRETS.append(updated)
                c.sdk(
                    "const email=await sdk.verifyPasswordResetCode(auth,arg.code);"
                    "if(email!==arg.email)throw Error('reset identity mismatch');"
                    "await sdk.confirmPasswordReset(auth,arg.code,arg.password);return true;",
                    {"code": mail["oobCode"], "email": c.email, "password": updated},
                )
                c.signout()
                c.login(c.password)
                c.text(
                    "The credentials are invalid or expired. Try again or reset your password."
                ).wait_for(timeout=15000)
                assert c.identity() is None
                c.login(updated)
                c.password = updated
                c.home()
                c.refresh("authorized-session")
                assert c.identity()["role"] == c.role
                c.record("actual_SDK_password_reset_old_password_denied_new_login_same_role")
                for width in [320, 390, 768, 1024, 1440]:
                    c.page.set_viewport_size({"width": width, "height": 1000})
                    c.page.wait_for_timeout(300)
                    c.home()
                    c.button("Account")
                    c.page.get_by_text("My Profile", exact=True).wait_for(timeout=15000)
                    c.home()
                    assert c.identity()["uid"] == c.uid
                    c.shot("responsive-" + str(width))
                c.record(
                    "actual_responsive_brand_and_Account_preserve_identity",
                    widths=[320, 390, 768, 1024, 1440],
                )
                assert not c.external and not c.errors
                c.save("PASS")
                results.append({"role": c.role, "status": "PASS"})
        except Exception as error:
            for c in [owner, tenant]:
                try:
                    c.shot("failure")
                    c.save("FAIL", error)
                except Exception:
                    pass
            print(safe(str(error)))
            (OUT / "summary.json").write_text(
                json.dumps({"status": "FAIL", "error": safe(error), "completed": results}, indent=2)
            )
            return 1
        finally:
            browser.close()
    (OUT / "summary.json").write_text(json.dumps({"status": "PASS", "cases": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

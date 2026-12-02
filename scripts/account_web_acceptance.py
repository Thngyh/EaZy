"""Genuine Flutter/Firebase Web SDK journeys; test faults explicitly labeled."""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import sync_playwright

OUT = Path(os.environ["EAZY_WEB_EVIDENCE_DIR"]).resolve()
assert OUT.is_relative_to(Path("/tmp")), (
    "Evidence must stay in a designated temporary directory"
)
ROOT = Path(__file__).resolve().parents[1]
SHOTS = OUT / "screenshots"
SHOTS.mkdir(exist_ok=True)
SECRETS = []


def safe(text):
    text = str(text)
    for value in sorted(SECRETS, key=len, reverse=True):
        if value:
            text = text.replace(value, "[REDACTED_SYNTHETIC_SECRET]")
    text = re.sub(r"https?://[^\s<>\"\']*\?[^\s<>\"\']*", "[QUERY_URL_REDACTED]", text)
    return re.sub(
        r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*", "[TOKEN_REDACTED]", text
    )


class Journey:
    def __init__(self, browser, name, role, fault=None, viewport=None, context=None):
        self.name, self.role = name, role
        self.email = name + "-" + uuid4().hex + "@eazy.test"
        self.password = "Browser-" + uuid4().hex + "9a"
        SECRETS.append(self.password)
        self.ctx = context or browser.new_context(
            viewport=viewport or {"width": 1440, "height": 1000}
        )
        self.page = None
        self.uid = None
        self.stage = "startup"
        self.steps = []
        self.events = []
        self.fault = fault
        self.faults = []
        self.errors = []
        self.external = []
        self.confirmed_intent = False
        self.allow_missing_intent_verification = False
        self.ctx.route("**/*", self.route)

    def route(self, r):
        req = r.request
        u = urlsplit(req.url)
        if u.hostname not in [
            "127.0.0.1",
            "localhost",
            "www.gstatic.com",
        ] and not req.url.startswith(("data:", "blob:")):
            self.external.append(u.hostname)
            r.abort()
            return
        if (
            req.method == "POST"
            and u.path == "/api/v1/account/registration-draft"
            and self.fault in ["draft-before", "draft-after"]
        ):
            mode = self.fault
            self.fault = None
            if mode == "draft-before":
                self.faults.append(
                    {
                        "fault": mode,
                        "effect": "connection aborted before backend",
                        "stage": self.stage,
                    }
                )
                r.abort("failed")
                return
            actual = r.fetch(timeout=20000)
            self.faults.append(
                {
                    "fault": mode,
                    "actual_backend_status": actual.status,
                    "client_status": 503,
                    "stage": self.stage,
                }
            )
            if actual.status != 200:
                r.fulfill(response=actual)
                return
            self.inject503(r)
            return
        if (
            req.method == "POST"
            and u.path == "/api/v1/account/onboarding"
            and self.fault == "onboarding-after"
        ):
            self.fault = None
            actual = r.fetch(timeout=20000)
            self.faults.append(
                {
                    "fault": "onboarding-after",
                    "actual_backend_status": actual.status,
                    "client_status": 503,
                    "stage": self.stage,
                }
            )
            if actual.status != 200:
                r.fulfill(response=actual)
                return
            self.inject503(r)
            return
        if (
            req.method == "POST"
            and u.path == "/api/v1/account/onboarding"
            and self.fault == "onboarding503"
            and self.stage == "onboarding"
        ):
            self.fault = None
            self.faults.append(
                {
                    "fault": "onboarding503",
                    "effect": "explicit503 before backend/worker",
                    "stage": self.stage,
                }
            )
            self.inject503(r)
            return
        if req.method == "POST" and u.path.endswith("/accounts:sendOobCode"):
            payload = req.post_data_json
            if payload.get("requestType") == "VERIFY_EMAIL":
                assert (
                    self.confirmed_intent or self.allow_missing_intent_verification
                ), "Verification email requested before confirmed durable intent"
                self.events.append(
                    {
                        "stage": self.stage,
                        "event": "verification_request_order",
                        "confirmed_backend_intent_preceded_send": self.confirmed_intent,
                        "explicit_missing_intent_negative": self.allow_missing_intent_verification,
                    }
                )
                if self.fault == "verification-email-failure":
                    self.fault = None
                    self.faults.append(
                        {
                            "fault": "verification-email-failure",
                            "effect": "one explicit provider rate-limit rejection",
                        }
                    )
                    r.fulfill(
                        status=400,
                        headers={
                            "access-control-allow-origin": "http://127.0.0.1:8145"
                        },
                        content_type="application/json",
                        body=json.dumps(
                            {
                                "error": {
                                    "code": 400,
                                    "message": "TOO_MANY_ATTEMPTS_TRY_LATER",
                                },
                            }
                        ),
                    )
                    return
        r.continue_()

    def inject503(self, r):
        r.fulfill(
            status=503,
            headers={
                "content-type": "application/json",
                "access-control-allow-origin": "http://127.0.0.1:8145",
                "cache-control": "private, no-store",
            },
            body=json.dumps(
                {
                    "error": {
                        "code": "ONBOARDING_UNAVAILABLE",
                        "message": "Explicit acceptance-test transient fault.",
                        "retryable": True,
                    }
                }
            ),
        )

    def on_response(self, r):
        u = urlsplit(r.url)
        if u.hostname not in ["localhost", "127.0.0.1", "www.gstatic.com"]:
            return
        item = {
            "stage": self.stage,
            "host": u.hostname,
            "path": u.path,
            "method": r.request.method,
            "status": r.status,
        }
        if u.path.startswith("/api/v1/"):
            try:
                data = r.json()
                if data.get("registration_intent_confirmed") is True:
                    assert data.get("reserved_role") == self.role
                    self.confirmed_intent = True
                item.update(
                    {
                        k: data[k]
                        for k in [
                            "role",
                            "reserved_role",
                            "email_verified",
                            "onboarding_state",
                            "revision",
                        ]
                        if k in data
                    }
                )
                if isinstance(data.get("error"), dict):
                    item["error_code"] = data["error"].get("code")
            except Exception:
                pass
        self.events.append(item)

    def new_page(self):
        page = self.ctx.new_page()
        self.page = page
        page.on("response", self.on_response)
        page.on(
            "pageerror",
            lambda e: self.errors.append({"stage": self.stage, "message": safe(e)}),
        )
        page.goto("http://127.0.0.1:8145", wait_until="load", timeout=30000)
        page.wait_for_selector(
            "flt-semantics-placeholder, flt-semantics", timeout=25000
        )
        self.semantics()
        page.get_by_role("button", name="Open your workspace", exact=True).wait_for(
            timeout=20000
        )
        self.click("Open your workspace")
        return page

    def semantics(self):
        self.page.wait_for_selector(
            "flt-semantics-placeholder, flt-semantics", timeout=25000
        )
        holder = self.page.locator("flt-semantics-placeholder")
        if holder.count():
            holder.first.evaluate("(n)=>n.click()")
            self.page.wait_for_timeout(150)

    def click(self, name):
        target = self.page.get_by_role("button", name=name, exact=True)
        target.wait_for(timeout=20000)
        try:
            target.click(timeout=3000)
        except Exception:
            self.page.mouse.move(
                self.page.viewport_size["width"] * 0.75,
                self.page.viewport_size["height"] * 0.8,
            )
            self.page.mouse.wheel(0, 1000)
            self.page.wait_for_timeout(200)
            target.click(timeout=5000)
        self.page.wait_for_timeout(150)

    def text(self, label):
        return (
            self.page.get_by_text(label, exact=True)
            .or_(self.page.get_by_label(label, exact=True))
            .or_(
                self.page.get_by_role(
                    "heading", name=re.compile("^" + re.escape(label))
                )
            )
            .first
        )

    def fill(self, label, value):
        field = self.page.get_by_role("textbox", name=label, exact=True)
        # Flutter virtualizes fields and a successful DOM click can land behind
        # fixed app bars/navigation. Scroll the real app until the whole field is
        # in the interaction area; never type blindly into an unfocused element.
        deadline = time.monotonic() + 12
        height = self.page.viewport_size["height"]
        while True:
            box = field.bounding_box() if field.count() else None
            if box and box["y"] >= 150 and box["y"] + box["height"] <= height - 130:
                break
            if time.monotonic() > deadline:
                raise AssertionError(
                    "Real input not within interactive viewport: " + label
                )
            self.page.mouse.move(self.page.viewport_size["width"] * 0.75, height * 0.6)
            self.page.mouse.wheel(0, -300 if box and box["y"] < 150 else 300)
            self.page.wait_for_timeout(150)
        field.click(timeout=3000)
        self.page.wait_for_timeout(150)
        self.page.keyboard.press("ControlOrMeta+A")
        self.page.keyboard.type(value, delay=5)
        entered = self.page.evaluate("""() => {
          let node = document.activeElement;
          while (node?.shadowRoot?.activeElement) node = node.shadowRoot.activeElement;
          return typeof node?.value === 'string' ? node.value : null;
        }""")
        # Compare only; never include generated passwords/profile values in logs.
        if entered != value:
            raise AssertionError("Real input focus/value was not confirmed: " + label)
        self.page.keyboard.press("Tab")
        self.page.wait_for_timeout(120)

    def check(self):
        checkbox = self.page.get_by_role("checkbox")
        try:
            checkbox.check(timeout=3000)
        except Exception:
            self.page.mouse.move(
                self.page.viewport_size["width"] * 0.75,
                self.page.viewport_size["height"] * 0.8,
            )
            self.page.mouse.wheel(0, 1000)
            self.page.wait_for_timeout(150)
            checkbox.check(timeout=5000)

    def sdk(self, code, arg=None):
        return self.page.evaluate(
            """async arg=>{const apps=await import('https://www.gstatic.com/firebasejs/12.12.0/firebase-app.js');const sdk=await import('https://www.gstatic.com/firebasejs/12.12.0/firebase-auth.js');const app=apps.getApp();const auth=sdk.getAuth(app);if(app.options.projectId!=='demo-eazy-local'||!auth.emulatorConfig||!['localhost','127.0.0.1'].includes(auth.emulatorConfig.host)||auth.emulatorConfig.port!==9099)throw Error('demo-only SDK guard '+JSON.stringify({project:app.options.projectId,name:app.name,emulator:auth.emulatorConfig,userPresent:auth.currentUser!==null}));const user=auth.currentUser;"""
            + code
            + "}",
            arg,
        )

    def identity(self):
        return self.sdk(
            "return user?{uid:user.uid,verified:user.emailVerified,role:(await user.getIdTokenResult()).claims.eazy_role??null}:null;"
        )

    def api(self, method, path, body=None):
        return self.sdk(
            "if(!user)throw Error('no signed-in demo user');const response=await fetch('http://127.0.0.1:8100/api/v1/'+arg.path,{method:arg.method,headers:{Authorization:'Bearer '+await user.getIdToken(),'Content-Type':'application/json'},...(arg.body===null?{}:{body:JSON.stringify(arg.body)})});let data;try{data=await response.json()}catch(e){data={}};return {status:response.status,data};",
            {"method": method, "path": path, "body": body},
        )

    def state(self, label):
        identity = self.identity()
        assert identity is not None
        if self.uid is None:
            self.uid = identity["uid"]
        assert self.uid == identity["uid"], "UID changed during same-account journey"
        env = {
            **os.environ,
            "PYTHONPATH": str(ROOT / "backend/src") + ":" + str(ROOT),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        result = subprocess.run(
            [
                os.environ["EAZY_TEST_PYTHON"],
                str(ROOT / "scripts/account_web_state.py"),
                self.uid,
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode:
            raise RuntimeError(
                "Sanitized state reader failed; exit=" + str(result.returncode)
            )
        data = json.loads(result.stdout)
        data["SDK_verified"] = identity["verified"]
        data["SDK_role"] = identity["role"]
        folder = OUT / "states"
        folder.mkdir(exist_ok=True)
        (folder / (self.name + "-" + self.stage + "-" + label + ".json")).write_text(
            json.dumps(data, indent=2) + "\n"
        )
        return data

    def shot(self, label):
        self.page.screenshot(
            path=str(SHOTS / (self.name + "-" + self.stage + "-" + label + ".png")),
            full_page=False,
        )

    def record(self, label, **details):
        self.steps.append({"step": label, "status": "PASS", **details})
        self.save()

    def save(self, status="RUNNING", error=None):
        result = {
            "case": self.name,
            "expected_role": self.role,
            "status": status,
            "steps": self.steps,
            "injected_faults": self.faults,
            "network_events": self.events,
            "unexpected_page_errors": self.errors,
            "external_hosts_blocked": self.external,
            "uid_sha256": hashlib.sha256(self.uid.encode()).hexdigest()
            if self.uid
            else None,
            "error": safe(error) if error else None,
            "actual_Flutter_Web_and_Firebase_SDK": True,
            "project": "demo-eazy-local",
        }
        (OUT / (self.name + "-results.json")).write_text(
            safe(json.dumps(result, indent=2)) + "\n"
        )

    def refresh(self, label):
        self.stage = "refresh-" + label
        self.page.reload(wait_until="load")
        self.semantics()
        self.page.get_by_role(
            "button", name="Open your workspace", exact=True
        ).wait_for(timeout=20000)
        self.click("Open your workspace")
        current = self.identity()
        assert current and current["uid"] == self.uid
        self.shot("restored")

    def register(self):
        self.stage = "register"
        self.new_page()
        self.click("Create an account")
        self.fill("Display name", "Web " + self.role.title() + " User")
        self.fill("Email address", self.email)
        self.fill("Password", self.password)
        self.fill("Confirm password", self.password)
        self.page.get_by_role("button", name=re.compile("^Account type ")).click()
        label = (
            "OWNER — manage your properties"
            if self.role == "OWNER"
            else "TENANT — join a tenancy"
        )
        self.page.get_by_role("menuitem", name=label, exact=True).click()
        self.check()
        self.click("Create account")

    def unverified(self):
        self.page.get_by_role("heading", name="Verify your email", exact=True).wait_for(
            timeout=25000
        )
        state = self.state("unverified")
        assert (
            not state["auth"]["verified"] and "eazy_role" not in state["auth"]["claims"]
        )
        assert state["firestore"]["accountRegistrationDrafts"]["role"] == self.role
        assert (
            state["firestore"]["accountRegistrationDrafts"]["intent_state"]
            == "confirmed"
        )
        assert (
            self.page.get_by_role(
                "button", name="Confirm account type", exact=True
            ).count()
            == 0
        )
        assert (
            self.page.get_by_role("button", name=re.compile("^Account type ")).count()
            == 0
        )
        self.shot("unverified")
        self.record(
            "fresh_registration_unverified_no_role", sdk_uid_matches_backend=True
        )

    def oob(self, kind):
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            with urllib.request.urlopen(
                "http://127.0.0.1:9099/emulator/v1/projects/demo-eazy-local/oobCodes",
                timeout=3,
            ) as r:
                data = json.load(r)
            found = [
                x
                for x in data["oobCodes"]
                if x["email"] == self.email and x["requestType"] == kind
            ]
            if found:
                item = found[-1]
                SECRETS.extend([item["oobCode"], item["oobLink"]])
                return item
            # Keep Playwright's request-routing dispatcher alive while polling
            # the emulator. Blocking Python sleep can stall a queued real SDK
            # request after a user clicks resend; retain the same 12s deadline.
            self.page.wait_for_timeout(100)
        raise RuntimeError("Expected synthetic mail action not generated")

    def verify(self):
        self.stage = "verification"
        item = self.oob("VERIFY_EMAIL")
        url = urlsplit(item["oobLink"])
        assert url.hostname in ["localhost", "127.0.0.1"] and url.port == 9099
        action = self.ctx.new_page()
        response = action.goto(item["oobLink"], wait_until="load")
        assert response.status == 200 and response.json()["authEmulator"]["success"]
        action.close()
        self.page.bring_to_front()
        self.click("I have verified my email")
        self.page.get_by_role(
            "heading", name="Finish your account setup", exact=True
        ).wait_for(timeout=20000)
        state = self.state("verified-before-onboarding")
        assert state["auth"]["verified"] and "eazy_role" not in state["auth"]["claims"]
        assert state["firestore"]["accountRegistrationDrafts"]["role"] == self.role
        assert (
            state["firestore"]["accountRegistrationDrafts"]["intent_state"]
            == "confirmed"
        )
        self.shot("verified-fixed-intent")
        self.record("email_action_via_real_emulator_browser_and_app_refresh")

    def onboarding(self):
        self.stage = "onboarding"
        self.check()
        self.click("Confirm account type")
        if self.name == "transient503":
            self.page.get_by_role(
                "heading", name="Finish your account setup", exact=True
            ).wait_for(timeout=20000)
            state = self.state("after-injected503")
            assert (
                "eazy_role" not in state["auth"]["claims"]
                and state["firestore"]["accountOnboarding"] is None
            )
            assert any(
                e.get("status") == 503 and e["path"] == "/api/v1/account/onboarding"
                for e in self.events
            )
            self.shot("after503")
            self.record("explicit503_not_faked_success_and_no_claim_write")
            self.check()
            self.click("Confirm account type")
        self.dashboard()
        state = self.state("onboarded")
        assert (
            state["auth"]["claims"].get("eazy_role") == self.role
            and state["SDK_role"] == self.role
        )
        assert (
            state["firestore"]["accountOnboarding"]["state"] == "complete"
            and state["firestore"]["accountClaimLocks"]["state"] == "released"
        )
        self.shot("dashboard")
        self.record("secure_onboarding_and_authoritative_dashboard", role=self.role)

    def dashboard(self):
        self.page.get_by_role(
            "heading",
            name="Your energy workspace"
            if self.role == "OWNER"
            else "Your home, in view",
            exact=True,
        ).wait_for(timeout=25000)

    def nav(self, name):
        self.shot("before-" + name.lower().replace(" ", "-"))
        if (
            not self.page.get_by_role("button", name=name, exact=True).count()
            and self.page.get_by_role(
                "button", name="Open navigation", exact=True
            ).count()
        ):
            self.click("Open navigation")
        if name == "Sign out":
            warning = self.page.locator(".firebase-emulator-warning").bounding_box()
            button = self.page.get_by_role(
                "button", name=name, exact=True
            ).bounding_box()
            assert (
                warning
                and button
                and button["y"] + button["height"] <= warning["y"] + 1
            ), "Logout is covered by the Local SDK warning"
        self.click(name)
        self.events.append(
            {
                "stage": self.stage,
                "action": "accessible real UI navigation",
                "control": name,
            }
        )

    def signout(self):
        self.nav("Sign out")
        self.page.get_by_role("heading", name="Sign in to EaZy", exact=True).wait_for(
            timeout=15000
        )
        assert self.identity() is None

    def login(self, password):
        self.fill("Email address", self.email)
        self.fill("Password", password)
        self.click("Sign in")

    def relogin(self):
        self.stage = "logout-login"
        self.signout()
        self.login(self.password)
        self.dashboard()
        self.state("relogin")
        self.record("logout_actual_SDK_session_cleared_and_same_uid_login")

    def profile_reset(self):
        self.stage = "profile-reset"
        self.nav("Account")
        self.text("Your account").wait_for(timeout=15000)
        name = "Updated " + self.role.title() + " Profile"
        self.fill("Display name", name)
        self.fill("Phone number (optional)", "+60999999999")
        self.click("Save profile")
        self.text("Profile saved.").wait_for(timeout=15000)
        state = self.state("profile-updated")
        assert (
            state["firestore"]["accountProfiles"]["username"] == name
            and state["firestore"]["accountProfiles"]["phone"] == "+60999999999"
        )
        assert state["auth"]["claims"].get("eazy_role") == self.role
        self.shot("profile")
        self.record("own_profile_management_without_role_change")
        revision = state["firestore"]["accountProfiles"]["revision"]
        assert (
            self.api(
                "PATCH",
                "account/profile",
                {
                    "username": "Concurrent Profile",
                    "phone": "+60999999999",
                    "revision": revision,
                },
            )["status"]
            == 200
        )
        self.fill("Display name", "Stale form edit")
        self.click("Save profile")
        self.text("Your profile changed. Reload it before saving again.").wait_for(
            timeout=15000
        )
        self.shot("revision-conflict")
        self.click("Reload profile")
        self.page.wait_for_timeout(250)
        self.fill("Display name", name)
        self.click("Save profile")
        self.text("Profile saved.").wait_for(timeout=15000)
        self.record(
            "real_profile_conflict409_reloads_authoritative_revision_and_allows_safe_save"
        )
        size = self.page.viewport_size
        self.page.set_viewport_size(
            {"width": size["width"] - 1, "height": size["height"]}
        )
        self.page.wait_for_timeout(500)
        self.text("Your account").wait_for(timeout=10000)
        self.record("responsive_rebuild_keeps_authorized_profile_route")
        self.stage = "password-change"
        updated = "Change-" + uuid4().hex + "7c"
        SECRETS.append(updated)
        self.fill("Current password", "Wrong-password-123")
        self.fill("New password", updated)
        self.fill("Confirm new password", updated)
        self.click("Change password")
        self.text(
            "The credentials are invalid or expired. Try again or reset your password."
        ).wait_for(timeout=15000)
        self.fill("Current password", self.password)
        self.fill("New password", updated)
        self.fill("Confirm new password", updated)
        self.click("Change password")
        self.text(
            "Password changed. Use your new password next time you sign in."
        ).wait_for(timeout=15000)
        old = self.password
        self.password = updated
        self.signout()
        self.login(old)
        self.text(
            "The credentials are invalid or expired. Try again or reset your password."
        ).wait_for(timeout=15000)
        assert self.identity() is None
        self.login(self.password)
        self.dashboard()
        self.record(
            "password_change_wrong_reauthentication_denied_valid_change_old_password_denied"
        )
        self.nav("Account")
        self.text("Your account").wait_for(timeout=15000)
        self.stage = "password-reset"
        self.click("Send password reset email")
        item = self.oob("PASSWORD_RESET")
        updated = "Reset-" + uuid4().hex + "8b"
        SECRETS.append(updated)
        self.sdk(
            "const email=await sdk.verifyPasswordResetCode(auth,arg.code);if(email!==arg.email)throw Error('reset identity mismatch');await sdk.confirmPasswordReset(auth,arg.code,arg.password);return {completed:true};",
            {"code": item["oobCode"], "password": updated, "email": self.email},
        )
        rejected = self.sdk(
            "try{await sdk.verifyPasswordResetCode(auth,arg);return {accepted:true}}catch(e){return {accepted:false,code:e.code}}",
            item["oobCode"],
        )
        assert rejected["accepted"] is False and rejected["code"] in [
            "auth/invalid-action-code",
            "auth/expired-action-code",
        ]
        invalid = self.sdk(
            "try{await sdk.verifyPasswordResetCode(auth,'not-a-real-code');return {accepted:true}}catch(e){return {accepted:false,code:e.code}}"
        )
        assert invalid["accepted"] is False
        self.record("consumed_and_invalid_action_codes_rejected_by_real_SDK")
        self.signout()
        self.login(self.password)
        self.text(
            "The credentials are invalid or expired. Try again or reset your password."
        ).wait_for(timeout=15000)
        assert self.identity() is None
        self.login(updated)
        self.password = updated
        self.dashboard()
        state = self.state("reset-new-password-login")
        assert state["auth"]["claims"].get("eazy_role") == self.role
        self.shot("reset-login")
        self.record(
            "real_Web_SDK_password_reset_old_password_denied_new_password_login",
            provider_action_completion="real SDK confirmPasswordReset against demo Auth emulator; no real mail",
        )

    def lifecycle(self):
        self.stage = "session-lifecycle"
        original = self.page
        self.new_page()
        self.page.get_by_role("heading", name="Sign in to EaZy", exact=True).wait_for(
            timeout=15000
        )
        assert self.identity() is None
        self.page.close()
        self.page = original
        original.bring_to_front()
        assert self.identity()["uid"] == self.uid
        self.record(
            "independent_tab_has_no_SESSION_user_original_tab_remains_signed_in"
        )
        refreshed = self.sdk(
            "await user.getIdToken(true);return {uid:user.uid,role:(await user.getIdTokenResult()).claims.eazy_role};"
        )
        assert refreshed["uid"] == self.uid and refreshed["role"] == self.role
        self.record(
            "real_SDK_forced_token_refresh_keeps_current_authority",
            not_natural_one_hour_expiry=True,
        )
        self.ctx.set_offline(True)
        try:
            self.click("Refresh overview")
            self.page.get_by_role("button", name="Retry", exact=True).wait_for(
                timeout=15000
            )
            self.shot("offline-visible-error")
        finally:
            self.ctx.set_offline(False)
        self.click("Retry")
        self.dashboard()
        self.page.get_by_role("button", name="Retry", exact=True).wait_for(
            state="hidden", timeout=15000
        )
        assert self.identity()["uid"] == self.uid
        self.record("actual_UI_disconnect_error_and_reconnect_retry_same_identity")
        for change in [
            {"role": "TENANT" if self.role == "OWNER" else "OWNER"},
            {"uid": "another-identity"},
        ]:
            response = self.api(
                "PATCH",
                "account/profile",
                {
                    "username": "Attempted Change",
                    "phone": None,
                    "revision": 1,
                    **change,
                },
            )
            assert response["status"] == 422
        assert (
            self.api(
                "PATCH",
                "account/profile",
                {"username": "Stale Edit", "phone": None, "revision": 0},
            )["status"]
            == 409
        )
        locked = self.api(
            "POST",
            "account/onboarding",
            {
                "username": "Attempted Change",
                "phone": None,
                "role": "TENANT" if self.role == "OWNER" else "OWNER",
                "acknowledged": True,
                "legal_version": "draft-2026-11-24",
            },
        )
        assert locked["status"] == 409
        self.record("profile_role_UID_injection422_and_permanent_role_switch409")
        state = self.state("lifecycle-final")
        assert state["auth"]["claims"]["eazy_role"] == self.role
        # Browser refresh must keep the current URL's supported deep-link route.
        self.page.goto("http://127.0.0.1:8145/#/account", wait_until="load")
        self.semantics()
        self.text("Your account").wait_for(timeout=20000)
        self.page.reload(wait_until="load")
        self.semantics()
        self.text("Your account").wait_for(timeout=20000)
        assert self.identity()["uid"] == self.uid
        self.shot("deep-link-profile-reload")
        self.record(
            "supported_account_deep_link_and_reload_restore_verified_account_route"
        )

    def normal(self, reopen=False):
        self.register()
        self.unverified()
        self.stage = "immutable-intent"
        wrong = "TENANT" if self.role == "OWNER" else "OWNER"
        response = self.api(
            "POST",
            "account/registration-draft",
            {
                "username": "Attempted Change",
                "phone": None,
                "role": wrong,
                "acknowledged": True,
                "legal_version": "draft-2026-11-24",
            },
        )
        assert response["status"] == 409
        assert (
            self.api(
                "POST",
                "account/onboarding",
                {
                    "username": "Attempted Change",
                    "phone": None,
                    "role": self.role,
                    "acknowledged": True,
                    "legal_version": "draft-2026-11-24",
                },
            )["status"]
            == 403
        )
        self.record("different_first_choice409_and_unverified_onboarding403")
        self.refresh("unverified")
        self.unverified()
        self.record("same_tab_refresh_restores_uid_and_server_choice")
        if reopen:
            self.stage = "reopen"
            self.page.close()
            self.new_page()
            self.page.get_by_role(
                "heading", name="Sign in to EaZy", exact=True
            ).wait_for(timeout=15000)
            assert self.identity() is None
            self.login(self.password)
            self.unverified()
            self.record("tab_close_ends_SESSION_and_relogin_restores_same_intent")
        self.verify()
        self.refresh("verified")
        self.page.get_by_role(
            "heading", name="Finish your account setup", exact=True
        ).wait_for(timeout=20000)
        assert (
            self.state("verified-after-reload")["firestore"][
                "accountRegistrationDrafts"
            ]["role"]
            == self.role
        )
        self.record("verified_roleless_reload_keeps_original_intent")
        self.onboarding()
        self.refresh("onboarded")
        self.dashboard()
        assert self.state("ready-after-reload")["SDK_role"] == self.role
        self.record(
            "onboarded_reload_preserves_session_and_server_authorized_dashboard"
        )
        self.relogin()
        self.profile_reset()
        self.lifecycle()
        assert not self.errors and not self.external


def main():
    selected = sys.argv[1:] or ["owner", "tenant"]
    results = []
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
        for name in selected:
            case = Journey(
                browser,
                name,
                "TENANT" if name.startswith("tenant") else "OWNER",
                "onboarding503" if name == "transient503" else None,
                viewport={"width": 390, "height": 844} if "mobile" in name else None,
            )
            try:
                case.normal(reopen=name.startswith("tenant"))
                case.save("PASS")
                results.append({"case": name, "status": "PASS"})
            except Exception as error:
                try:
                    if case.identity():
                        case.state("failure-before-cleanup")
                except Exception:
                    pass
                try:
                    case.shot("failure")
                    (OUT / (name + "-failure-aria.txt")).write_text(
                        safe(case.page.locator("body").aria_snapshot())
                    )
                except Exception:
                    pass
                case.save("FAIL", error)
                results.append({"case": name, "status": "FAIL", "error": safe(error)})
            finally:
                case.ctx.close()
    print(json.dumps(results, indent=2))
    return 0 if all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

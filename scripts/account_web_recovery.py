"""Bounded actual-UI interruption acceptance; no source modification or synthetic SDK."""

import json
import urllib.request

from account_web_acceptance import OUT, Journey, safe
from playwright.sync_api import sync_playwright


def run_case(browser, name, fault):
    c = Journey(browser, name, "OWNER", fault)
    try:
        c.register()
        c.stage = "interrupted-draft"
        c.page.get_by_role("heading", name="Check your account", exact=True).wait_for(
            timeout=20000
        )
        state = c.state("before-recovery")
        assert (
            not state["auth"]["verified"] and "eazy_role" not in state["auth"]["claims"]
        )
        assert (
            state["firestore"]["accountOnboarding"] is None
            and state["firestore"]["accountClaimLocks"] is None
        )
        assert len(c.faults) == 1
        draft = state["firestore"]["accountRegistrationDrafts"]
        assert (
            (draft is None) if fault == "draft-before" else (draft["role"] == "OWNER")
        )
        c.shot("interruption-visible")
        c.record(
            "interruption_preserved_same_Auth_identity_no_role_or_worker_lock",
            fault=fault,
            durable_intent=draft is not None,
        )
        if name == "draft-missing-reopen":
            c.stage = "missing-intent-reopen"
            c.page.close()
            c.new_page()
            c.page.get_by_role("heading", name="Sign in to EaZy", exact=True).wait_for(
                timeout=15000
            )
            assert c.identity() is None
            c.login(c.password)
            c.page.get_by_role(
                "heading", name="Verify your email", exact=True
            ).wait_for(timeout=20000)
            assert (
                c.state("relogin-unverified")["firestore"]["accountRegistrationDrafts"]
                is None
            )
            assert not any(
                e.get("event") == "verification_request_order" for e in c.events
            )
            assert (
                c.page.get_by_role(
                    "button", name="Resend verification email", exact=True
                ).count()
                == 0
            )
            # Explicit malicious direct SDK action: UI must not send before intent,
            # but server must remain safe even if a client bypasses that sequence.
            c.allow_missing_intent_verification = True
            c.sdk("await sdk.sendEmailVerification(user); return true;")
            item = c.oob("VERIFY_EMAIL")
            action = c.ctx.new_page()
            response = action.goto(item["oobLink"], wait_until="load")
            assert response.status == 200 and response.json()["authEmulator"]["success"]
            action.close()
            c.page.bring_to_front()
            c.sdk("await sdk.reload(user); await user.getIdToken(true); return true;")
            c.click("Check account status")
            c.page.get_by_role(
                "heading", name="Finish your account setup", exact=True
            ).wait_for(timeout=20000)
            c.text(
                "Your original registration choice could not be recovered. No account type has been selected for you. Contact support before continuing."
            ).wait_for(timeout=10000)
            assert (
                c.page.get_by_role(
                    "button", name="Confirm account type", exact=True
                ).count()
                == 0
            )
            assert (
                c.page.get_by_role(
                    "button", name=__import__("re").compile("^Account type ")
                ).count()
                == 0
            )
            state = c.state("verified-missing-intent-no-role")
            assert (
                state["auth"]["verified"] and "eazy_role" not in state["auth"]["claims"]
            )
            assert (
                state["firestore"]["accountRegistrationDrafts"] is None
                and state["firestore"]["accountOnboarding"] is None
            )
            request = {
                "username": "Invented Choice",
                "phone": None,
                "role": "OWNER",
                "acknowledged": True,
                "legal_version": "draft-2026-11-24",
            }
            for path in ["account/registration-draft", "account/onboarding"]:
                denied = c.api("POST", path, request)
                assert denied["status"] == 409
                assert denied["data"]["error"]["code"] == "REGISTRATION_INTENT_REQUIRED"
                assert denied["data"]["error"]["retryable"] is False
            c.shot("safe-support-required")
            c.record(
                "lost_unsaved_intent_reopen_verified_user_cannot_reselect_or_onboard",
                recovery="operator support required, no special migration",
            )
        else:
            if fault == "draft-before":
                c.click("Try again")
                c.unverified()
                c.record("same_session_retry_saves_original_intent")
            else:
                c.stage = "saved-intent-reopen"
                c.page.close()
                c.new_page()
                c.page.get_by_role(
                    "heading", name="Sign in to EaZy", exact=True
                ).wait_for(timeout=15000)
                assert c.identity() is None
                c.login(c.password)
                c.unverified()
                c.record("saved_backend_intent_recovers_after_response_loss_and_reopen")
                # The initial confirmation response was lost: strict ordering sent
                # no email. Reopening retrieves confirmed intent; user explicitly
                # requests the first email through the real recovery control.
                with urllib.request.urlopen(
                    "http://127.0.0.1:9099/emulator/v1/projects/demo-eazy-local/oobCodes",
                    timeout=3,
                ) as response:
                    codes = json.load(response)["oobCodes"]
                assert not any(
                    item["email"] == c.email and item["requestType"] == "VERIFY_EMAIL"
                    for item in codes
                )
                c.click("Resend verification email")
                c.record("confirmed_intent_reopen_explicit_first_email_request")
            c.verify()
            c.onboarding()
        assert not c.external and not c.errors
        c.save("PASS")
        return {"case": name, "status": "PASS"}
    except Exception as e:
        try:
            c.state("failure-before-cleanup")
        except Exception:
            pass
        try:
            c.shot("failure")
            (OUT / (name + "-failure-aria.txt")).write_text(
                safe(c.page.locator("body").aria_snapshot())
            )
        except Exception:
            pass
        c.save("FAIL", e)
        return {"case": name, "status": "FAIL", "error": safe(e)}
    finally:
        c.ctx.close()


def main():
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
        results = [
            run_case(b, name, fault)
            for name, fault in [
                ("draft-before-retry", "draft-before"),
                ("draft-after-reopen", "draft-after"),
                ("draft-missing-reopen", "draft-before"),
            ]
        ]
    print(json.dumps(results, indent=2))
    return 0 if all(x["status"] == "PASS" for x in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

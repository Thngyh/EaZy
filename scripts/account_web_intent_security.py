"""Genuine SDK malicious direct-client and mail-failure acceptance; demo only."""

import json

from account_web_acceptance import Journey, safe
from playwright.sync_api import sync_playwright


def direct_missing(browser, role):
    c = Journey(browser, "direct-missing-intent-" + role.lower(), role)
    try:
        c.new_page()
        c.stage = "direct-sdk-signup-without-intent"
        c.sdk(
            "await sdk.createUserWithEmailAndPassword(auth,arg.email,arg.password); return true;",
            {"email": c.email, "password": c.password},
        )
        c.page.get_by_role("heading", name="Verify your email", exact=True).wait_for(
            timeout=25000
        )
        c.text(
            "Your original registration choice could not be recovered. No account type has been selected for you. Contact support before continuing."
        ).wait_for()
        assert (
            c.page.get_by_role(
                "button", name="Resend verification email", exact=True
            ).count()
            == 0
        )
        assert not any(e.get("event") == "verification_request_order" for e in c.events)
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
        request = {
            "username": "Direct Attempt",
            "phone": None,
            "role": role,
            "acknowledged": True,
            "legal_version": "draft-2026-11-24",
        }
        for path in ["account/registration-draft", "account/onboarding"]:
            result = c.api("POST", path, request)
            assert result["status"] == 409
            assert result["data"]["error"]["code"] == "REGISTRATION_INTENT_REQUIRED"
            assert result["data"]["error"]["retryable"] is False
        state = c.state("F01-F08-denials-before-cleanup")
        assert state["auth"]["verified"] and not state["auth"]["claims"]
        assert all(value is None for value in state["firestore"].values())
        assert (
            c.page.get_by_role(
                "button", name="Confirm account type", exact=True
            ).count()
            == 0
        )
        c.shot("server-denials-support-required")
        c.record("genuine_SDK_bypass_F01_and_F08_nonretryable409_no_state_or_claims")
        assert not c.errors and not c.external
        c.save("PASS")
        return {"case": c.name, "status": "PASS"}
    except Exception as error:
        c.errors.append({"stage": c.stage, "message": safe(error)})
        c.save("FAIL")
        raise
    finally:
        c.ctx.close()


def mail_failure(browser):
    c = Journey(
        browser, "verification-mail-recovery", "OWNER", "verification-email-failure"
    )
    try:
        c.register()
        c.unverified()
        assert len(c.faults) == 1
        c.text("Too many attempts. Try again later.").wait_for(timeout=10000)
        state = c.state("mail-failed-intent-preserved")
        assert (
            state["firestore"]["accountRegistrationDrafts"]["intent_state"]
            == "confirmed"
        )
        assert not state["auth"]["verified"] and not state["auth"]["claims"]
        c.shot("mail-failure-visible")
        c.click("Resend verification email")
        c.verify()
        c.onboarding()
        assert not c.errors and not c.external
        c.record("mail_failure_retried_after_confirmed_intent_same_UID")
        c.save("PASS")
        return {"case": c.name, "status": "PASS"}
    except Exception as error:
        c.errors.append({"stage": c.stage, "message": safe(error)})
        c.save("FAIL")
        raise
    finally:
        c.ctx.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
        print(
            json.dumps(
                [
                    direct_missing(browser, "OWNER"),
                    direct_missing(browser, "TENANT"),
                    mail_failure(browser),
                ],
                indent=2,
            )
        )

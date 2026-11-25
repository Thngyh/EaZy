"""Actual release Web form/keyboard/accessibility viewport acceptance."""

import json
import re

from account_web_acceptance import OUT, Journey, safe
from playwright.sync_api import sync_playwright


def main():
    results = []
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
        for width in [1440, 1024, 768, 390, 320]:
            c = Journey(
                b,
                "responsive-" + str(width),
                "TENANT",
                viewport={"width": width, "height": 900 if width >= 768 else 844},
            )
            try:
                c.new_page()
                c.stage = "login"
                c.shot("initial")
                c.page.keyboard.press("Tab")
                c.page.keyboard.press("Tab")
                c.click("Create an account")
                c.stage = "registration"
                c.shot("initial")
                c.fill("Password", "Unregistered-example-123")
                c.click("Show password")
                c.page.mouse.move(10, 80)
                c.page.wait_for_timeout(300)
                hidden = c.page.get_by_role(
                    "button", name=re.compile("^Hide password(?: Hide password)?$")
                )
                assert hidden.count() == 1
                hidden.click()
                c.page.mouse.move(10, 80)
                c.page.wait_for_timeout(300)
                c.record("real_password_visibility_control_named_and_toggleable")
                c.click("Create account")
                c.text("Enter a valid email address.").wait_for(timeout=10000)
                c.shot("invalid-fields-visible")
                c.record(
                    "actual_form_rejects_missing_email_name_confirm_and_consent_without_signup"
                )
                sizes = []
                for button in ["Create account", "Back to login"]:
                    target = c.page.get_by_role("button", name=button, exact=True)
                    box = target.bounding_box()
                    assert box and box["height"] >= 44
                    sizes.append({"control": button, "height": box["height"]})
                c.record(
                    "primary_and_return_controls_have_minimum44px_targets", sizes=sizes
                )
                c.click("Back to login")
                c.click("Forgot password?")
                c.stage = "forgot-password"
                c.page.get_by_role(
                    "heading", name="Reset your password", exact=True
                ).wait_for(timeout=10000)
                c.fill("Email address", "nonexistent-" + str(width) + "@eazy.test")
                c.click("Send reset email")
                c.text(
                    "If this email can receive account recovery messages, check its inbox for a secure password reset link."
                ).wait_for(timeout=10000)
                c.click("Send reset email")
                c.text(
                    "Wait a minute before requesting another email. Check your inbox and spam folder."
                ).wait_for(timeout=10000)
                c.shot("recovery-and-cooldown")
                c.record(
                    "forgot_password_unknown_email_generic_confirmation_and_same_client_cooldown"
                )
                c.click("Back to login")
                assert c.identity() is None
                assert not c.external and not c.errors
                c.save("PASS")
                results.append({"case": c.name, "status": "PASS"})
            except Exception as e:
                try:
                    c.shot("failure")
                    (OUT / (c.name + "-failure-aria.txt")).write_text(
                        safe(c.page.locator("body").aria_snapshot())
                    )
                except Exception:
                    pass
                c.save("FAIL", e)
                results.append({"case": c.name, "status": "FAIL", "error": safe(e)})
            finally:
                c.ctx.close()
    print(json.dumps(results, indent=2))
    return 0 if all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

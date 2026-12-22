"""Additional genuine browser adverse/session cases. No real accounts or cloud."""

import json
import os
import subprocess
import time

from account_web_acceptance import OUT, ROOT, Journey, safe
from playwright.sync_api import sync_playwright


def admin(c, action):
    result = subprocess.run(
        [
            os.environ["EAZY_TEST_PYTHON"],
            str(ROOT / "scripts/account_web_admin.py"),
            c.uid,
            action,
        ],
        env={
            **os.environ,
            "PYTHONPATH": str(ROOT / "backend/src") + ":" + str(ROOT),
            "PYTHONDONTWRITEBYTECODE": "1",
        },
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, "Synthetic local admin action failed"


def checkpoint(c, name, run):
    try:
        run(c)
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


def setup(c):
    c.register()
    c.unverified()
    c.verify()


def committed_loss(c):
    setup(c)
    c.stage = "committed-response-loss"
    c.fault = "onboarding-after"
    c.check()
    c.click("Confirm account type")
    c.dashboard()
    assert len(c.faults) == 1 and c.faults[0]["actual_backend_status"] == 200
    assert c.api("GET", "account")["data"]["role"] == "OWNER"
    posts = [
        e
        for e in c.events
        if e.get("method") == "POST" and e.get("path") == "/api/v1/account/onboarding"
    ]
    assert len(posts) == 1 and posts[0]["status"] == 503
    # Token role is a cache, never authority. Force genuine propagation to inspect
    # it after the UI has already reconciled the real server's completed state.
    c.sdk("await user.getIdToken(true);return true;")
    state = c.state("reconciled-without-second-submit")
    assert (
        state["auth"]["claims"]["eazy_role"] == "OWNER" and state["SDK_role"] == "OWNER"
    )
    assert state["firestore"]["accountOnboarding"]["state"] == "complete"
    assert state["firestore"]["accountClaimLocks"]["state"] == "released"
    c.shot("reconciled")
    c.record(
        "committed200_client503_reconciles_current_server_role_without_second_onboarding",
        onboarding_posts=1,
    )
    finance = c.api("GET", "wallets/personal")
    assert finance["status"] == 403
    assert finance["data"]["error"]["code"] == "SIMULATION_DISABLED"
    c.record("running_application_financial_access_denied_without_enabling_simulation")


def deny_current(c):
    setup(c)
    c.onboarding()
    c.stage = c.name
    time.sleep(1.2)  # Auth validSince uses seconds; one predetermined boundary wait.
    action = "disable" if c.name == "disabled-user" else "revoke"
    admin(c, action)
    assert c.api("GET", "account")["status"] == 401
    c.click("Refresh overview")
    c.page.get_by_role("heading", name="Access changed", exact=True).wait_for(
        timeout=15000
    )
    assert (
        c.page.get_by_role("heading", name="Your energy workspace", exact=True).count()
        == 0
    )
    c.shot("protected-subtree-cleared")
    c.record("current_" + action + "_denied401_and_protected_subtree_removed")
    c.signout()
    c.login(c.password)
    if action == "disable":
        c.text(
            "The credentials are invalid or expired. Try again or reset your password."
        ).wait_for(timeout=15000)
        assert c.identity() is None
        c.record("disabled_user_cannot_log_in")
        admin(c, "enable")
        c.login(c.password)
    c.dashboard()
    assert c.identity()["uid"] == c.uid
    c.record("fresh_authorized_login_after_revocation_or_synthetic_reenable")


def secure_context(p, profile, phase):
    ctx = p.chromium.launch_persistent_context(
        str(profile),
        executable_path="/usr/lib/chromium/chromium",
        chromium_sandbox=True,
        headless=True,
        viewport={"width": 1440, "height": 1000},
        args=["--disable-dev-shm-usage", "--disable-background-networking"],
    )
    probe = ctx.new_page()
    probe.goto("chrome://sandbox")
    status = probe.inner_text("body")
    assert "You are adequately sandboxed." in status
    probe.close()
    evidence = OUT / "browser-restart-sandbox.json"
    records = json.loads(evidence.read_text()) if evidence.exists() else []
    records.append(
        {"phase": phase, "chromium_sandbox": True, "actual_sandbox_status": status}
    )
    evidence.write_text(json.dumps(records, indent=2) + "\n")
    return ctx


def restart(c, p):
    c.register()
    c.unverified()
    c.stage = "browser-restart"
    profile = OUT / "private-secure-restart-profile"
    c.ctx.close()
    ctx = secure_context(p, profile, "restarted")
    c.ctx = ctx
    ctx.route("**/*", c.route)
    c.page = None
    c.new_page()
    c.page.get_by_role("heading", name="Sign in to EaZy", exact=True).wait_for(
        timeout=15000
    )
    assert c.identity() is None
    c.login(c.password)
    c.unverified()
    c.record(
        "actual_Chromium_process_restart_same_profile_fresh_tab_SESSION_cleared_server_intent_recovered",
        browser_restore_last_session="not enabled; restore-settings behavior is not claimed",
    )


def main():
    results = []
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
        for name, run in [
            ("committed-response-loss", committed_loss),
            ("revoked-user", deny_current),
            ("disabled-user", deny_current),
        ]:
            results.append(checkpoint(Journey(b, name, "OWNER"), name, run))
        profile = OUT / "private-secure-restart-profile"
        ctx = secure_context(p, profile, "initial")
        c = Journey(None, "browser-restart", "TENANT", context=ctx)
        results.append(checkpoint(c, c.name, lambda case: restart(case, p)))
    print(json.dumps(results, indent=2))
    return 0 if all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Fail-closed real browser bootstrap checks, without replacing SDK functions."""

import json

from account_web_acceptance import Journey, safe
from playwright.sync_api import sync_playwright


def main():
    results = []
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
        c = Journey(b, "bootstrap-negative-config", "OWNER")
        try:
            c.new_page()
            c.stage = "negative-config"
            checks = c.page.evaluate("""async()=>{
                const base={host:'localhost',options:{apiKey:'demo-api-key',appId:'1:000000000000:web:0000000000000000000000',messagingSenderId:'000000000000',projectId:'demo-eazy-local',databaseURL:'http://localhost:9000?ns=demo-eazy-local'}};
                const changes=[{host:'remote.example.test'},{options:{...base.options,projectId:'not-demo-rejected'}},{options:{...base.options,apiKey:'not-a-local-key'}},{options:{...base.options,authDomain:'remote.example.test'}}];
                const outcomes=[];
                for(const change of changes){try{await globalThis.eazyPrepareLocalAuth(JSON.stringify({...base,...change}));outcomes.push(false)}catch(e){outcomes.push(e.message==='Invalid Local Auth configuration.')}}
                return {rejected:outcomes,actual_binding_still_valid:globalThis.eazyVerifyLocalAuth()};
            }""")
            assert (
                checks["rejected"] == [True] * 4
                and checks["actual_binding_still_valid"]
            )
            c.record(
                "invalid_host_project_key_and_extra_options_rejected_before_SDK_reinitialization",
                **checks,
            )
            assert not c.external and not c.errors
            c.save("PASS")
            results.append({"case": c.name, "status": "PASS"})
        except Exception as e:
            c.save("FAIL", e)
            results.append({"case": c.name, "status": "FAIL", "error": safe(e)})
        finally:
            c.ctx.close()
        c = Journey(b, "bootstrap-asset-interrupted", "OWNER")
        c.stage = "asset-interrupted"
        try:
            c.ctx.route("**/firebase_auth_bootstrap.js", lambda r: r.abort("failed"))
            page = c.ctx.new_page()
            c.page = page
            page.on("response", c.on_response)
            page.goto("http://127.0.0.1:8145", wait_until="load")
            c.semantics()
            c.text(
                "Startup failed. Check the selected environment configuration and authentication service."
            ).wait_for(timeout=20000)
            assert (
                c.page.get_by_role(
                    "button", name="Open your workspace", exact=True
                ).count()
                == 0
            )
            assert not any(
                e.get("host") == "www.gstatic.com" and "firebase-" in e.get("path", "")
                for e in c.events
            )
            c.shot("failed-closed-before-SDK")
            c.record(
                "missing_Local_bootstrap_asset_stops_before_Firebase_initialization"
            )
            c.save("PASS")
            results.append({"case": c.name, "status": "PASS"})
        except Exception as e:
            c.save("FAIL", e)
            results.append({"case": c.name, "status": "FAIL", "error": safe(e)})
        finally:
            c.ctx.close()
    print(json.dumps(results, indent=2))
    return 0 if all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

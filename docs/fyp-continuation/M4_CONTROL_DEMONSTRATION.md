# M4 — isolated synthetic prepaid and supply demonstration

1 December 2026 (Asia/Kuala_Lumpur). **LOCAL SOFTWARE PASS; overall FYP PARTIAL.**
This is neither Stage 5B posting nor physically commissioned power control.

## Scope and boundaries

The existing portable model now lives in `backend/src/eazy/demonstrations`, inside
the application wheel. The authenticated Local API and existing yellow/white
Flutter application provide the complete two-person demonstration. The normal
`main.dart` entrypoint, IdentityGateway, ApiClient and current point permissions
are reused. The separate Static Preview is untouched.

Both backend and Flutter require explicit `EAZY_CONTROL_DEMO_ENABLED=true`.
Backend startup requires development/test, emulators and exact `demo-eazy-local`;
Staging rejects the flag. A dedicated device listener exposes no user demo routes.
Disabled Local returns domain409 rather than pretending an authorized user lost
scope; absent/expired sessions return200/available:false. Real scope revocation
still returns404. Experimental Local routes are omitted from the shared OpenAPI
schema; the original Local/Staging contract equality assertion passes unchanged.

Owner starts/resets a confirmed scenario; Tenant may simulate a positive integer
top-up on a currently granted prepaid point. Owner Stop survives top-up. Zero with
unresolved eligible-transfer policy remains UNKNOWN; an explicitly labelled
fixture can demonstrate the post-evaluation zero case. Restore cannot bypass zero
or a safety lock. Monitor-only points cannot acquire prepaid top-up/cutoff behavior.
No reference-cycle denominator or30/10% policy is invented; percentage is unknown.
Observed-cost navigation reuses the existing separate non-posting pricing page.

Desired, queued, delivered, fictional observation and physical state remain
separate. Offline is not Off; delivery is not confirmation; expired/superseded
commands cannot execute. Physical state is always UNKNOWN. No actuator transport,
wallet operation, ingestion call, external service or financial deduction is used.

Sessions are ephemeral and process-local:32 points,900-second idle expiry,
128 actions/session, explicit scenario reset. This is not distributed idempotency
or durable financial state. Scope is rechecked before cached replay and views.
Response uncertainty retains the exact operation key/body and hides uncertain
credit until explicit retry. No background worker or automatic financial retry.

## Actual verification

Evidence root `/tmp/eazy-fyp2-m4-20261201`; commands, exits and timings in
`commands.jsonl`. Private identities, tokens, browser screenshots, emulator state
and build artifacts stay out of Git. See [source manifest](M4_Source_Manifest.json)
and [sanitized evidence index](M4_Validation_Summary.json).

| Check | Actual result |
| --- | --- |
| Full backend, `pytest -m 'not emulator'` |864 passed;42 emulator deselected |
| Full genuine Auth/Firestore/RTDB, `--run-emulator` |42 passed; no skipped tests |
| Ruff CI scope + format, mypy backend/simulator |PASS;70 typed source files |
| Repository file/link/secret-pattern safeguards |PASS; not a credential audit certification |
| Flutter analysis + complete tests |PASS;163 tests, including9 new demo cases |
| Demo-enabled normal `main.dart` release Web |PASS; actual browser target |
| Default Local normal release Web |PASS; default demo flag false |
| Staging example-template release Web |Compile PASS; intentionally blank cloud settings, no cloud acceptance claim |
| Genuine Chromium156/Firebase Web SDK12.12.0 |Owner1440 and Tenant390 journeys PASS |
| Native Android/Windows execution for M4 |Not executed locally; updated-head CI required |

The browser used genuine HTTPS SDK downloads and actual local Firebase identities,
API and independent onboarding worker. Current enforced network policy19→20 allows
gstatic; normal verified HTTPS returned200, not a fixture or TLS bypass. Desktop
and mobile screenshots were inspected. Assertions cover shared scenario, explicit
Owner Stop, post-effect injected503 then same-key200, exactly one fictional top-up
(10000→11000 sen), preserved Stop, Tenant restore403, Owner polling, browser
refresh retaining session, safety-blocked restore, offline/expiry/delivery versus
observation, physical UNKNOWN and tenancy-end same-token404 clearing cached credit.
Unexpected browser network requests and page errors:0.

The real-emulator regression independently hashes all Firestore application data
before/after demonstration operations: unchanged. The fictional top-up creates no
ledger/wallet documents; financial fingerprint remains unchanged after explicit
tenancy revocation. That test's isolated financial collections are initially empty;
the complete original Wallet integration/reconciliation suite also passes. Browser
fixtures separately retain their existing financial fingerprint unchanged.

## Failures retained and scoped corrections

1. Initial focused Flutter run:4 passed/5 failed because the new page used shared
   empty/error widgets under an unbounded scroll constraint. Only the new page's
   bounded containers changed. Initial excessive raw output was not fully retained;
   the failure summary and pre-fix source remain. Nine focused and163 full tests pass.
2. First full backend run:863 passed/1 failed at the original shared schema equality
   assertion. Local experimental routes are now excluded from that schema. No
   original assertion was edited; subsequent full864 passes.
3. First real browser run remains FAIL. Its screenshot visibly shows Owner Stop
   Active and the actual action returned200; the observer incorrectly required an
   exact label where Flutter merged adjacent text. Only the new browser locator
   changed to match the containing rendered semantic label. Second complete journey
   passes with the same business assertions; future failures also save ARIA evidence.
4. An extra broad lint sweep outside the established CI scope reported27 historical
   account browser-helper findings under root rules. Those files are unchanged.
   Required CI lint scope, including both new/modified demo helpers, passes.

The browser service had loaded the pre-schema-fix router object; only OpenAPI
visibility changed afterwards. Full unit and42 emulator tests execute the final
router bytes. Flutter source is unchanged between the genuine browser build and
the final source manifest. Existing WASM dry-run/Firebase interop and Cupertino
font warnings remain; release JavaScript success is not WASM acceptance.

## Preservation and remaining gates

Ten original worktrees match the original HEAD/branch/status/index-diff/worktree-
diff and recorded file hashes. Original CORS patch SHA256 remains
`87d7fa2074af8751140cbad364ed2b67f966cbe6e9387e9fc2ad1963ebd6144a`.
Fourteen critical Wallet P1/accounts/security/rules/dependency files are unchanged.
PR9–17 heads, bases, OPEN/Draft states remain unchanged; repository remains private.
Main remains `15037f05be3bf746e841bfebe6fafb9a3f7cad0f`.

Historical Wallet and Device Binding concurrency risks remain OPEN. Stage5B
P01–P11, real30/10% credit semantics, physical hardware, external push delivery,
cloud acceptance and human evaluation remain independently gated. M5 advisory
forecasting/analysis and durable local notifications, followed by M6 integrated
evidence, are still work to complete. No main merge or deployment is authorized.

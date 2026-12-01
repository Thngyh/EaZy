# M5 — advisory analysis and local notification workflow

1 December 2026 (Asia/Kuala_Lumpur). **LOCAL SOFTWARE PASS; overall FYP PARTIAL.**
No real-world forecasting accuracy, actual push delivery or cloud acceptance claim.

## Data boundary and implementation

The existing authorized point history feeds preprocessing, analysis, the API and
the production Flutter UI. No separate notebook application, fake Firebase SDK,
paid AI service or new dependency is used. Backend and Flutter both require an
explicit Local `EAZY_ANALYSIS_ENABLED=true`; Staging rejects that flag. New Local
routes are absent from the public Staging router and shared OpenAPI contract.
The device listener still returns before any user-feature router is installed.

Existing daily aggregates are **PARTIAL / complete:false**. They are not silently
upgraded to complete daily consumption. The target is observed allocated daily
kWh under comparable reporting. Missing, gapped, unallocated, quarantined,
baseline-only, inconsistent-origin and earlier-binding days cannot train it.
Analysis uses at most90 calendar days from one current point/binding/source and
requires42 eligible consecutive days through yesterday. Today's incomplete bin
and future bins are excluded. Zero observations are valid; missing stays unknown.
Legitimate existing Decimal `1E-9` output is accepted without relaxing the external
telemetry input contract. Malformed/naive periods are excluded; invalid stored
numbers fail closed. Dataset hashes, exclusions, source and exact periods are returned.

Three baselines (last value, previous-seven mean, weekly seasonal naive) are
compared with actually fitted, standardized ridge regression. Fixed features are
lag1, lag7 and prior-seven mean; alpha1. Training/validation/test targets are split
chronologically approximately60/20/20 after seven context days. Validation MAE
selects the method; rounded equal scores prefer the earlier simpler baseline.
Test scores never select the method. Evaluation uses a fixed training fit and
rolling one-day forecasts with previously observed lags; it is not a multiday
fixed-origin forecast. Scaling and evaluation coefficients use training data only.
The next unobserved-day model separately refits all available past observations.
The UI names the date and selected method, even when a baseline wins.

Results identify units, coefficients, MAE/RMSE, zero-safe MAPE exclusions, split
indices and method version. There is no calibrated interval, monthly extrapolation
or credit-depletion estimate. Applicable Custom Pricing can supply a separately
labelled experimental cost using Decimal and the immutable rate-version ID; this
is neither Stage5A measured billing evidence nor a wallet deduction or official bill.
Unavailable/unsupported rates remain unavailable. Existing pricing code is unchanged.

Statistical anomalies use causal14-day median/MAD with checks against the two
previous matching weekdays. They are labelled STATISTICAL ANOMALY, not trained ML
fault detection. Original four rule alerts remain unchanged. No output identifies
an appliance, proves danger, guarantees savings or authorizes electricity control.
Read-only analysis does not persist. Explicit Save Evaluation creates one immutable
`analysisRuns` record per dataset/model/rate combination, with current point scope
inside the transaction. History remains scoped; prior records are not overwritten.

## Notification workflow

The inbox explicitly pulls bounded pages of committed rule events and saved
analysis, plus independently enabled synthetic control history. Deterministic
per-point/per-recipient event identities suppress duplicate refreshes; read state
is per-recipient. A rolling-window index does not create a second notice for the
same statistical event. Missing legacy origin remains UNVERIFIED.

Rule history can also produce a reporting-recovery notice after a later, fresh,
accepted current-binding observation. A quarantined/old/unbound reading is not
recovery. Pilot status must agree with the latest valid sensor event. This says
reporting was observed again, never that electricity is physically on. The
recovery predicate has actual-service unit coverage; no physical hardware claim.

`notificationIntents` persist before mock delivery. No external side effect occurs
inside a retried transaction callback. Mock attempts use a30-second durable lease,
three-attempt budget and bounded2/4/8-second retry delays. Response loss/process
failure retains IN_FLIGHT until expiry; replay never pretends a lost response was
successful. A deterministic mock receipt is explicitly not real FCM delivery or
an exactly-once external transport guarantee. Current scope is checked for list,
refresh, read, claim and completion, including same-key replay after revocation.
The only production-composed adapter is `MockDelivery`; no real token or transport
can be supplied through the API. Low-credit thresholds/cycles remain unapproved;
this implementation does not calculate30/10% or invent a denominator.

Refresh is an explicit bounded pull, not a background scheduler guarantee. Rule
sources examine10 events/page; analysis examines one bounded run/page; control
examines at most250 existing entries and returns10/page. Inbox reads cap50/page.
Historical notifications are distinct from current live conditions. Cloud indexes,
retention, fan-out, consent, FCM delivery and multi-instance worker policy remain
future independently approved deployment work.

## Actual evidence and failures retained

Evidence root `/tmp/eazy-fyp2-m5-20261201`; exact commands/exits in `commands.jsonl`.
Private identities, tokens, screenshots, emulator state and logs remain outside Git.
The [source manifest](M5_Source_Manifest.json) and [evidence index](M5_Validation_Summary.json) fix reviewed bytes.

| Check | Actual result |
| --- | --- |
| Complete backend regression |932 passed;43 emulator deselected |
| Genuine Auth/Firestore/RTDB full suite |43 passed; no skips |
| Focused genuine analysis/inbox integration |1 passed; concurrent evaluations200/200, identical immutable ID |
| Flutter analysis and full tests |175 passed; analysis checked separately |
| Genuine normal `main.dart` analysis release |PASS, with both Local analysis/demo opt-ins |
| Real Chromium/Firebase SDK browser, first and final source-labelled builds |Owner1440 and Tenant390 PASS on both builds |
| New-head Windows/Android CI |Not yet published at this checkpoint; do not substitute M4 results |

The browser fixture contains two explicitly generated70-day aggregate series, not
70 elapsed acquisition days or real PZEM measurements. Its artificial binding date
and synthetic operator writes are recorded. The API never generates replacement
history for missing user data. A separate sparse pilot point correctly returns
insufficient history. Actual Firebase Web SDK12.12.0, local Auth/Firestore, normal
API and independent onboarding worker execute the application. No SDK fixture or
response substitution is used. Network/page errors and unexpected requests:0.

Both viewports verify actual learned ridge output on the controlled history,
source/partial labels, insufficient-data behavior, saved statistical history,
durable notification presentation, independent Owner/Tenant read/delivery states,
browser refresh, and same-token tenancy-end404 clearing private history. Final
screenshots were visually inspected: provenance persists while scrolling and
notification timestamps reuse the existing MYT formatter. Original account,
Wallet, CORS and security assertions are unchanged.

The genuine emulator regression hashes all application collections before/after
reads, then permits only `analysisRuns` and `notificationIntents` for evaluation
and delivery. Unrelated records and financial fingerprints remain unchanged.
Exactly one evaluation and one recipient notification persist; one mock attempt
is recorded. Pre-cleanup counts/digests are saved in `finally`, including failures.

Initial new Flutter integration had21 compile errors from using the wrong shared
component signatures and nullable-map access. Only new page code was corrected
to the actual Notice/PageHeading/EmptyView interfaces. The failed analysis log is
retained; no test assertion was weakened. A later analysis run found three empty-list
type-inference warnings in the new tests; explicit Data lists fixed those without
changing assertions. Analysis and12 focused tests then pass. Original historical script lint
limitations remain recorded in M4, not repaired by unrelated edits.

## Controlled model evaluation — do not hide false positives

`backend/tools/analysis_evaluation.py` records exact values, seeds, model-source
hashes, splits, coefficients and every candidate's validation/held-out metrics.
On controlled autoregression, ridge wins validation; constant and weekly cases
select last-observation and seasonal baselines. This validates software behavior,
not generalization to real households.

The original unseasonal MAD method produced **16 false positives /56 eligible
benign weekly days**. That evaluation JSON is preserved. Past-week guarding was
then implemented and separately evaluated with all original assertions retained:

| Synthetic scenario | TP | FP | FN | TN |
| --- | --- | --- | --- | --- |
| Flat observations plus three spikes |3|0|0|53|
| Benign recurring weekly changes |0|0|0|56|
| Genuine zero observations |0|0|0|56|
| Additional spike above weekly load |1|0|0|55|

These scenarios informed the method; they are not an independent real-world
validation set. Repeating weekly abnormalities can be missed; irregular benign
changes can still alert. The advisory-only interpretation and source limitations
remain visible. No real-world sensitivity, specificity or superiority is claimed.

## Preservation and remaining gates

M4 published source remains35c87b319ffffcc75e3f6ecd0d0f763c701abc07 with exact-head
CI46471822198 SUCCESS, Windows864/Linux864/Firebase42 and actual Android APK;
[annotation evidence](CI_35c87b3_Summary.json). Its full workflow-log download was
denied by the enforced network endpoint; no TLS/proxy bypass was attempted.
Current resumed environment revision21 is observed current but reports network
enforcement state UNKNOWN. Normal verified SDK HTTPS200 and the genuine browser
execution succeed; do not describe that state as an enforcement attestation.

No original worktree/PR9–17/main, Wallet P1 implementation, claims-writing boundary,
security/CORS code, rules, dependency or lockfile is changed by M5. Historical
Wallet and Device Binding risks remain OPEN. Real household data/consent,
hardware/runtime validation, actual FCM, cloud acceptance, financial P01–P11 and
human FYP evaluation remain independently gated. M6 integrated source/wheel/image,
traceability and final Draft review evidence still need completion.

# FYP local completion — failures and evidence limits

VERIFIED LOCAL EVIDENCE, 26 November 2026, Asia/Kuala_Lumpur. Earlier evidence is
retained in the designated temporary evidence directory; later passes do not erase it.

## Reproduced failures and corrections

- First new alert unit run:26 passed/1 failed because the new test expected
  OWNER_REQUIRED while the unchanged management contract returns FORBIDDEN. Corrected
  only this new test to assert the actual403 boundary. No existing test was edited.
- First full backend run:692 passed/1 failed. Conditional route registration broke the
  existing A1 assertion that Local/Staging OpenAPI paths match. Kept that assertion;
  registered identical contracts and denied Staging alert operations in the service
  dependency. Four permanent regressions verify403/no writes/private-cache headers.
- First Flutter run:132 passed/8 failed. Four new tests asserted cost text before the
  lazy list built it; their drivers now scroll before asserting. Four exposed a real
  unbounded ErrorView inside an alert ListView; bounded that error area. Negative
 401/403/404/503 checks still require prior data/config to disappear.
- Genuine browser observation found the old property dropdown merged into the card's
  heading and inaccessible as an independent control. A Tenant with one approved point
  also exposed point-tile merging. Separate semantics containers preserve
  the exact original DropdownButtonFormField type, its actions, visuals and all existing
  tests. An initial redundant button flag exposed duplicate controls and was removed.
  Permanent coverage asserts a labelled button with a real tap action and opens it.
- Other browser-driver failures involved off-screen lazy Flutter semantics, role mapping
  of the alert history as a banner, and exact-label assumptions on list tiles. Retained
  screenshots/ARIA snapshots/failed attempts. Drivers use observed native semantics and
  genuine wheel scrolling; no DOM fixture, API response substitute or hidden assertion.
- Genuine browser detection then reproduced fallback requests to fonts.gstatic.com for
  Noto Sans Symbols. The new report's decorative right-arrow was the only new symbol
  absent from the existing copy. Replaced it with the word `to`. No network-policy,
  certificate, TLS, proxy, dependency or font download workaround was introduced.
  The normal genuine Firebase SDK HTTPS path stays verified separately.
- The original full emulator invocation actually executed38 cases (the intended
  deselection used a root-relative node ID and did not take effect):37 passed/1 failed.
  The failing Wallet scenario completed its original200/200 concurrency/idempotency,
  balanced-ledger and balance assertions, then could not connect to its hardcoded8081
  direct-rules URL.8081 is reserved in this environment. A temporary copy changes only
  that one URL to18081 and passes every original assertion. Do not call this an untouched
  full-suite pass or a Wallet logic correction. Source and assertions remain unchanged.
- Routine authoring/tool failures (Ruff imports/captured loop variables/formatting,
  newer Dart lints and commands initially run outside the Flutter/backend project)
  remain in commands/logs. Corrected working directories and only new/authorized source.
  No lint suppression, assertion removal, lockfile change or retry-until-green financial
  sampling was used.

- Artifact packaging rerun initially reused an already patched verification tree, so
  git apply correctly rejected existing new files. The helper now creates a fresh
  baseline directory on every invocation and checks/reconstructs every final byte.
  This was an artifact-helper failure, not an application or regression-test failure.

## Scope and remaining limitations

- PASS applies to explicitly tested local workflows. Staging/Production acceptance,
  service-account/IAM, Billing, public invocation/abuse/cost decisions, email delivery,
  legal text and native-device compatibility remain separately gated.
- No Android SDK/adb or Windows runtime exists on this Linux executor. No current-source
  APK/device/Windows execution is claimed, and older PR16 CI is not substituted.
- Custom fixed-rate configuration remains future-Malaysian-month-only. The demo uses an
  explicitly documented synthetic historical service-clock fixture for the current month.
  A newly configured normal account does not obtain a retroactive current-month policy.
  No TNB numeric accuracy, complete bill or real payment processing is claimed.
- Consumption is accepted observed partial evidence. Counter baselines establish no
  measured delta. Missing periods remain UNKNOWN. Boundary-spanning allocation, gaps,
  quarantined epochs and physical coverage retain the original conservative semantics.
  No cross-point whole-property totals or financial posting are added.
- Rules evaluate the latest accepted current-binding evidence, at most128 samples.
  They are deterministic sampled conditions, not continuous physical fault confirmation.
  Evaluation is explicit or the original simulator's opt-in flag; no durable cloud
  scheduler, background delivery guarantee, FCM or predictive AI exists. Worst-case
  evaluation reads up to128 checkpoints plus128 readings, as well as scope/rule/state
  documents; this is bounded local behavior, not an approved public-cloud cost plan.
- Sustained detection requires sufficient contiguous observed samples. Windows exceeding
  the sample bound may remain unproven. Cooldowns are per rule, policy revision and
  binding. Configuration edits preserve immutable versions and event thresholds/duration.
  Re-evaluating one observation creates no duplicate event; a new revision may establish
  a new detection under that revision.
- Events have historical DETECTED status; they do not claim a currently active/resolved
  physical fault. UI saves one common cooldown across enabled rules. The API supports
  bounded per-rule values. Advanced acknowledgement/escalation/delivery is outside scope.
- History uses stable hashed-ID pagination and sorts loaded events by event time. Reports
  embeds only the first history page, not a complete newest-first feed or a guaranteed
  time-filtered alert export. The full point Alert history exposes further pages. No
  PDF/CSV export, fabricated weekly bill, overlapping totals or whole-month accuracy.
- Historical **Device Binding concurrency stays OPEN**. Original uncaptured onboarding
  double503 is **not uniquely attributable retrospectively**; successful later samples
  do not close that historical uncertainty. Wallet P1/source/five-attempt semantics remain
  intact; no claim of permanent closure follows solely from a successful run.

## Hardware integration still required

Real authenticated provisioning/rotation, secure ingress and calibration; independently
verified sensor units/timing/counter precision; epoch/replacement/reset reconciliation;
offline buffering and reconnect behavior; installation/coverage verification. Any relay
control requires separate safety design, desired/pending/confirmed state, authorization,
expiry and real acceptance. No physical energization or disconnection was attempted.

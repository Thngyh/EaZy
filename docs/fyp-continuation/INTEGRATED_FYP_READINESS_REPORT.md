# Integrated FYP software candidate — review report

Prepared 1 December 2026 (Asia/Kuala_Lumpur); raw evidence retains its actual UTC
timestamps. **Determination: PARTIAL — verified Local demonstration; Draft review
only. Not merge, Staging, Production, real-payment or physical-control readiness.**

## Source and scope

Repository `Thngyh/EaZy` remains PRIVATE. Canonical development branch:
`integration/fyp2-completion`; main baseline
`15037f05be3bf746e841bfebe6fafb9a3f7cad0f`; integrated starting PR17 source
`32c6f8772d58554f8ef08c248db00009112caab0`.

Current production application files match
`168dfce9e65e4b5a4a33fa949b45019c23d5c7a7`. Subsequent M6 changes are validation
adapters, fixtures and documentation. The final review head is the exact canonical
head recorded by the consolidated Draft PR/publication receipt; the integrated
source manifest fixes reviewed file bytes without a self-referential commit hash.

Preserved: normal Flutter entrypoint/UI/gateways, two roles/current tenancy,
account intent/claims boundary, Wallet P1, CORS/security, rules, locks, original
worktrees, existing PR9–17 and the separate Static Preview. No deployment, Billing/
IAM change, real account operation, registry publication, firmware upload or mains
operation occurred.

The source history is deliberately separated into reviewable packages:
M0 `055d76f`, M1 `3537b59`, CI/lint `b561289`/`ee99910`, firmware `d1fa932`,
reproduced contention/firmware contracts `5df7a96`, fictional control `35c87b3`,
analysis/inbox `eb2883c`, grounded point advice `168dfce`, then M6 evidence.
Historical PR12–16 are already in PR17 ancestry. PR11 telemetry was explicitly
reconciled; overlapping PR10 sources were not blindly imported again. No historical
branch was rewritten or closed.

## Delivered behavior

The existing app now supports the Local synthetic telemetry vertical slice,
read-only/quality-aware monitoring and reports, isolated fictional prepaid/control
scenarios, actual learned forecasting beside baselines, statistical review history,
grounded observed-week advice and a scoped durable mock-notification inbox.

- Telemetry uses a dedicated verified-TLS Local ingress, immutable source/binding/
  epoch, strict ACK/replay and RTDB projection recovery. Pilot evidence remains
  non-billable and separate from simulator pricing inputs.
- Firmware implements portable PZEM/RTC/queue/ACK and Arduino SD/OLED/Wi-Fi/HTTPS
  software. Actual ESP32 targets compile. Hardware assumptions are unverified;
  `kHardwareConfirmed=false`, no relay GPIO and no upload/runtime claim.
- Fictional credit is separate from Wallet/ledger state. Owner Stop survives top-up;
  zero/safety/expiry/offline/observation distinctions remain. Physical supply is
  always UNKNOWN. Fixed10000→8500 inputs and30/10 message examples are operator
  fixtures, not an implemented consumption algorithm, denominator/cycle or
  automatic financial threshold rule.
- Analysis accepts only one currently scoped point/source/binding.90-day bounded
  preparation preserves PARTIAL coverage and unknown gaps.42 consecutive eligible
  days are a technical minimum, not an accuracy guarantee. The forecast is the
  next unobserved local day after the last history day, explicitly dated; it is not
  total household demand or an independently validated tomorrow/cloud forecast.
- Grounded advice compares available observed weeks, reports a source-limited
  recorded high day and actual statistical-review counts. Missing/zero histories
  are distinguished. No appliance, fault cause, guaranteed saving or credit-depletion
  claim is made. Versioned insight identity keeps older evaluations immutable.
- Notifications persist before mock delivery, suppress duplicate source identities,
  retain per-recipient read state and recheck current scope through claim/completion.
  No external delivery occurs inside retried transactions. Mock delivery is not FCM
  acceptance or an exactly-once external-transport guarantee.

Details and minimum40-scenario classifications are in
[requirements traceability](REQUIREMENTS_TRACEABILITY.md),
[M4](M4_CONTROL_DEMONSTRATION.md), [M5](M5_ADVISORY_ANALYSIS_AND_NOTIFICATIONS.md)
and [firmware validation](FIRMWARE_VALIDATION.md).

## Executed validation

| Evidence | Actual result / limit |
| --- | --- |
| Current complete backend |937 passed;43 emulator deselected; includes M6 adapter tests |
| Current full genuine Auth/Firestore/RTDB |43 passed; no skips; original Wallet200/200 assertions retained |
| Ruff/format/mypy/repository safeguards |PASS;78 typed backend/simulator files; no dependency/lock changes |
| Flutter complete regression |175 passed; final source analysis PASS; no UI source changes after source-labelled build |
| Genuine Web, M4 |Owner desktop/Tenant mobile: same-key503 recovery, Stop/top-up, safety, expiry, observation and scope clearing PASS |
| Genuine Web, final analysis |Both roles: actual model, source-limited advice, missing history, persisted evaluation/inbox, refresh and revocation PASS |
| Genuine fresh accounts |Owner20 and Tenant22 original assertions PASS: registration, immutable intent/reopen, verification, worker onboarding, login, profile/password conflicts/reset, session/reconnect/deep link |
|30/10 fixture presentation |Both roles display actual scoped inbox examples; automatic threshold evaluation remains false |
| Interactive startup |Bounded `--serve --serve-seconds 3` starts owned services, actual health200, then cleans up; no public preview opened |
| Historical M5 hosted CI |`eb2883c`, run46678361937 all3 jobs SUCCESS: Linux932/Windows932/Firebase43; actual Android APK157365293 bytes |
| Current application-source CI |`168dfce`, run46686082635 all3 jobs SUCCESS: Linux935/Windows935/Firebase43; actual Android APK157365293 bytes |
| Firmware |49 native cases,60 actual backend-schema contracts, sanitizers; actual default/adapter target builds in CI |
| Current/new review-head CI |Inspect final publication receipt/checks; older CI is not substituted for missing head execution |
| Android device / Windows Flutter runtime |BLOCKED / NOT EXECUTED; APK compilation and Windows backend tests are distinct |

Exact machine-generated JUnit counts/hashes and real APK evidence are in
[historical M5 CI](CI_eb2883c_Summary.json) and [current application-source CI](CI_168dfce_Summary.json). Normal complete workflow-log and emulator
JUnit downloads were attempted and denied by the result-storage network endpoint.
The artifact exists; its raw XML was not retrieved. Local full JUnit is preserved.
Check annotations derive executed counts from actual runner XML; they do not
replace missing raw logs. Final-head results must be reported separately.

Real account/browser tests use the genuine Firebase Web SDK12.12.0 and only local
Auth/Firestore/API/worker services. OOB verification/reset completes in the emulator;
no real email is delivered. Roleless-account rules, initial role intent and sole
privileged claims writer remain unchanged. User-confirmed manual deletion of two
disposable real Staging accounts was neither repeated nor independently verified.

## Current wheel and offline image

Trusted application wheel:73 production modules,115659 bytes, SHA256
`9b9cde45f6e028303a8865e07566e1d51578b372b5ba4edc7fd06c82cf47c040`.
All packaged bytes, METADATA/WHEEL/RECORD and approved Wallet P1 bytes are verified.
46 reused official dependency wheels freshly match the unchanged lock hashes;
cached Hatchling1.33.0 and its build-backend RECORD provenance are verified.

Actual current offline image:
`sha256:d284ba190ebb3a9a02b8458a982839db81e116e45474f06b6001872f903acd6d`,
184763184 bytes, local tag `eazy-fyp2:offline-9b9cde45f6e0`. No repository digest is
claimed for this unpublished local image. Canonical cached base metadata:

| Base | Image ID | Repository digest |
| --- | --- | --- |
| Python3.12.14-slim-bookworm |`sha256:febd0be41adb897a0ab8f1f1c693d8912669ea60c4940e076e9946b60e210ef0`|`python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e`|
| uv0.12.23 |`sha256:2832daefdfaee215fd647b8bc850821ece2a4c4f7703a11895c6d4631ef0858e`|`ghcr.io/astral-sh/uv@sha256:61d393e44e249f2e4b526b6c7ddcecce245946826e608e11c93ad4f5bba55b21`|

Build uses the existing offline target, frozen dependencies, `--network=none` and
a verified read-only wheelhouse. Runtime validation uses the same managed local
Docker socket, non-root65532:65532, read-only root, dropped capabilities,
no-new-privileges and no host ports. Installed source/dependencies and canonical
OS CA bundle/root fingerprints are checked; no trust import/bypass or scanner install.

The14-case runtime validation covers installed-source/CA/filesystem audit, nine
fail-closed profiles, and actual default8080/custom9123 HTTP behavior including
authentication/email/role/expiry errors, closed docs, private no-store/security
headers, wire-level413, CORS and disabled Finance/Device/analysis routes. Firebase/
ADC are explicitly synthetic doubles, with real cloud HTTP/credential discovery
forbidden. This proves current image/runtime isolation, not Cloud IAM/Firebase acceptance.

Prior wheel/image `a5827e08…` / `c809cd5a…` validated the pre-grounded-advice source
and are retained as historical evidence. Each initial audit encountered a private
umask fixture-mount permission failure. Explicit0755 directory/0644 nonsensitive
fixture modes corrected the harness only; private evidence roots stayed0700 and
the application image's non-root/read-only boundaries were not weakened.

## Actual model and performance evidence

The reproducible synthetic evaluation fixes seed20261201, values, source hash,
features, coefficients and chronological splits. Example held-out errors:

| Controlled dataset / method | Validation MAE kWh | Test MAE kWh | Test RMSE kWh |
| --- | --- | --- | --- |
| Autoregression / last value |0.093926|0.090785|0.117039|
| Autoregression / seven-day mean |0.105381|0.112152|0.138505|
| Autoregression / seasonal naive |0.179685|0.152510|0.203452|
| Autoregression / learned ridge |0.074817|0.075746|0.088962|
| Weekly / seasonal naive (selected) |0|0|0|
| Weekly / learned ridge |0.065914|0.064554|0.077078|
| Constant / last value (selected) |0|0|0|

The original unseasonal detector's16 benign weekly false positives remain recorded.
The revised past-week guard passes the specified controlled scenarios; those
scenarios informed its design and are not an independent real-world validation
set. Repeating abnormalities may be missed; no sensitivity/specificity guarantee.

Seven opportunistic current-harness verified-TLS batch observations, including the
failed first browser-observer setup, took0.205159–0.385976 seconds. Each batch has
three accepted electrical observations plus two status records; all five replay
ACKs are DUPLICATE, projection SYNCED and financial fingerprints unchanged. These
are varied local fixture conditions, not a controlled/cloud/physical benchmark.
End-to-end dashboard visibility and induced projection-recovery times are not
quantified; polling intervals are not latency guarantees. The concurrency reports
retain every bounded trial and its actual failure/observation limitations.

## Risks, uncompleted acceptance and exact future approvals

1. **Wallet and Device Binding concurrency remain OPEN.** Preserve natural failures,
   injected budget checks and all pre-cleanup evidence/limitations. Green CI and
   finite samples do not prove permanent resolution. Independent human financial/
   security review is still required before merge or expanded financial use.
2. **FinancialP01–P11** need explicit decisions on cycles/denominators, threshold
   crossings/re-arm, Auto Transfer ordering/fairness, settlement/adjustments and
   related gates. No real collection/payment, measured-usage debit or financial
   authority is enabled by fictional controls or message examples.
3. **Hardware/M3** needs exact board/PZEM/wiring review, qualified safety supervision,
   RTC/calibration/SD power-loss/OLED/Wi-Fi/TLS runtime evidence and separate upload
   approval. Physical switching/feedback requires its own approved design and test.
4. **Real data/AI** needs authorized data/consent, sufficient measured history,
   quality/coverage acceptance and independent temporal/false-alert evaluation.
   No actual appliance diagnosis, household forecast accuracy or saving claim yet.
5. **FCM/exports** need consent/delivery/retention/index/scheduler decisions. PDF/
   Excel scope and semantics are not approved: propose current-point/date/source/
   coverage/rate-version fields, exclude credentials/unneeded PII, and decide
   post-tenancy access and downloaded-file retention before implementation.
6. **Native/UAT** requires actual Android device and Windows Flutter execution,
   human usability/accessibility and academic evaluation. No study or supervisor
   approval is implied by generated documentation.
7. **Cloud A1** remains a preparation decision only: independent project,
   asia-southeast1, one shared HTTPS backend, verified email/two roles/current scope,
   Finance/Ingress/AI execution/physical control disabled. Actual public invocation,
   backend read-only Auth and privileged-worker IAM/invocation, service-account/
   rules/indexes/credentials, email/password policy/legal text and isolated UAT
   require separately approved human/operator action. No console action was performed.
8. **Cost/abuse**: RM30/month is a planning target, not a hard cap. Current official
   prices/FX/free-tier eligibility and live IAM permissions remain unverified here;
   use the dated A1 approval pack and reverify at execution. L0/L1/L2 distributed-
   abuse/public-endpoint decision remains open. Bounded per-instance limits/pulls
   are not distributed protection or a spending guarantee.
9. **Git/release**: one consolidated Draft review is authorized; merge, branch
   rewriting, old-PR mutation, image publication, cloud provisioning/deployment,
   Billing/IAM changes and real account operations are not. Obtain a concrete new
   approval for any such operation after independent review and exact-head checks.

## Recommendation and reproducibility

Proceed with **Draft code review of this integrated Local candidate** while keeping
the above release gates explicit. Do not mark it fully verified or deployable.
Use [the runbook](DEMO_RUNBOOK.md), [traceability](REQUIREMENTS_TRACEABILITY.md),
[assistance/review disclosure](AI_ASSISTANCE_AND_REVIEW.md) and the current
[source manifest](M6_Source_Manifest.json) and [artifact/evidence manifest](M6_Artifact_Manifest.json). All original worktree/PR preservation checks and final remote
head/CI receipts must accompany publication; no original PR is retargeted or merged.

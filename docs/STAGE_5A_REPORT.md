# Stage 5A implementation notes

- Root review: the supplied Stage 5 Readiness Review (read-only; full billing not ready).
- Approved restriction: Non-posting pricing/observed usage previews only.
- Mainline baseline: `65cf4b8cd23d932f031cfae91050df7bdb4f0503`.
- Billing input: existing `usageAggregates/{monitoring_point_id}_month_{UTC start}`, no checkpoint scanning.
- Data states: PARTIAL observations, baseline-only and unknown, unallocated exclusion, gaps/quarantine blocked.
- Rate history: versioned immutable create-only revision evidence and mutable point schedule.
- Cost precision: Decimal(50), unrounded string plus ROUND_HALF_UP whole-sen preview.
- TNB: framework remains unverified; no numeric TNB cost.
- Financial invariant: Preview API never calls wallet service, does not create wallets, operations or ledger.
- Frontend: Pricing screen from Point details, plus authorization-restored Wallet History page.
- Current state: Draft PR #8; original head CI verified, additional review validation below.

## IMPLEMENTATION EVIDENCE — review on 28 October 2026 (Asia/Kuala_Lumpur)

The requested [Actions run 40652478471](https://github.com/Thngyh/EaZy/actions/runs/40652478471)
for source commit `1b6e76cb16d983f31c0754565380f1a8666a2180` completed successfully.
Both `foundation` and `windows-timezone` jobs succeeded; there were no failed jobs to repair or rerun.
Job logs, including actual build output, were checked rather than inferring build execution from a step label.

| Original head check | Actual result |
| --- | --- |
| Ruff format/lint and mypy | Passed; 35 source files type checked |
| Ubuntu Python unit suite | 113 passed, 15 emulator tests deselected, 1 warning |
| Real Auth/Firestore/RTDB emulator suite | 15 passed, 113 unit tests deselected, 6 warnings |
| Windows runtime-only startup/timezone and Python suite | Passed; 113 passed, 15 deselected, 1 warning |
| Dart formatting / Flutter analysis | Passed / no issues |
| Flutter tests | 36 passed |
| Flutter Web build | Passed; `build/web` produced |
| Android debug build | Passed; `build/app/outputs/flutter-apk/app-debug.apk` produced |
| Lockfile/generated configuration and repository safeguards | Passed |

### Schedule supersession and cross-month review

The approved model supports one pending schedule. A replacement cancels the prior pending
revision for its entire never-active lifetime, even when the replacement moves to a different
month. That month therefore uses the preceding active rate, or has no effective rate if none
has activated. An already-active revision is retained when scheduling another future rate.
The global `supersedes_id` exclusion is consistent with this rule; no pricing algorithm change
was necessary. For 5.75 observed kWh, an active November rate of RM0.50 produces 288 sen;
replacing pending December RM0.60 with January RM0.70 leaves December at 288 sen and January
at 403 sen. These are partial, non-posting subtotals, not complete bills.

Added regression coverage:

- Repeated replacement chains, both with and without an active rate, moving the pending month
  earlier/later and replacing it repeatedly in the same month; old revisions remain unchanged.
- Exact Malaysia new-year activation at `2026-12-31T16:00:00Z`; a just-activated January rate
  cannot be replaced by another January rate, and a February schedule does not supersede it.
- Real Firestore transactions for November/December/January selection, UTC aggregate bounds,
  immutable rate evidence, and unchanged financial collections. Existing concurrent CAS and
  tenancy-revocation tests remain in place.
- Repeated preview reads preserve all in-memory records, including existing sentinel evidence
  in all six protected financial collections; stale configuration writes also leave state unchanged.
- Flutter rate-history details and replacement provenance; selecting a preview month sends that
  month in a GET and displays the returned period without wallet requests.
- Wallet History page-two denial for each of 401/403/404 clears rows/cursors and requires explicit
  restart from page one. A transport failure retains rows and retries the same page-two cursor.

The only application change in this review fixes the Flutter rate label: an absent active or
scheduled revision now displays `Not configured`, while an actual TNB revision displays
`TNB unverified`. Previously every null rate, including an absent revision, was labelled as TNB.

### Local validation of review changes

Genuine Windows SDK execution: Python 3.12.10, Flutter 3.47.8, Dart 3.13.7; locked dependencies.
Hosted CI separately uses pinned Python 3.12.14. No dependency upgrades were made.

| Check | Actual result |
| --- | --- |
| Focused pricing unit suite | 13 passed, 1 warning |
| Ruff format/lint | Passed after correcting loop-variable captures in the new emulator test |
| mypy | Passed; 35 source files |
| Full non-emulator Python suite | 118 passed, 16 deselected, 1 warning |
| Windows standalone timezone/startup test | 1 passed |
| Repository file/link/secret-pattern safeguard | Passed |
| Dart formatting / Flutter analysis / widgets | Passed / no issues / 41 passed |
| Firebase emulators / Web / Android builds | Not run locally for this review; fresh hosted CI required |

Initial local Ruff lint rejected four loop-variable captures (`B023`) in the new emulator test;
explicit callback bindings fixed them and the complete lint check then passed. This was a test
authoring failure, not a failure in the requested original Actions run.

Known warnings in original CI: Starlette/httpx test-client deprecation, Firestore positional
query-filter warnings, and Flutter future support warnings for Gradle/AGP/Kotlin versions.
They did not fail checks; dependency/toolchain changes are outside this focused review.

### Fresh hosted CI — completed successfully

[Actions run 40654720293](https://github.com/Thngyh/EaZy/actions/runs/40654720293)
validated source commit `ef422cdac258181a7c958fc46a3e8d065dbe8252`.
Both `foundation` (job `122702868318`) and `windows-timezone` (job `122702868596`)
completed successfully. Completed job logs confirm the following results:

| Check | Actual result |
| --- | --- |
| Ruff format/lint | Passed; 52 Python files formatted |
| mypy | Passed; 35 source files |
| Ubuntu Python unit suite | 118 passed, 16 emulator tests deselected, 1 warning |
| Real Auth/Firestore/RTDB emulator suite | 16 passed, 118 unit tests deselected, 6 warnings |
| Windows runtime-only startup/timezone | 1 test passed, before development dependencies were installed |
| Windows Python regression suite | 118 passed, 16 deselected, 1 warning |
| PowerShell/Bash Flutter bootstrap and lockfile reproducibility | Passed |
| Committed Dart formatting / Flutter static analysis | Passed / no issues |
| Flutter tests | 41 passed |
| Flutter Web build | Passed; actual `build/web` output confirmed |
| Android debug build | Passed; actual `build/app/outputs/flutter-apk/app-debug.apk` output confirmed |
| Committed SDK-generated configuration | Passed |
| Repository safeguard | Passed; 144 files, 155 local Markdown links, secret-pattern checks |

There were no failed or skipped validation steps in this fresh run. The Python deselections
separate unit and emulator suites; they are not skipped tests. Existing warnings are as listed
above. Emulator execution and Web/Android builds were performed in hosted CI, not locally.
No rerun of the successful original run was needed: pushing the review's source/test changes
triggered this new full validation run.

This final evidence update is committed separately and changes only this Markdown report.
The workflow filters out documentation-only updates, so its tested SHA is the source commit
above; a successful CI run is not claimed for a different SHA. Executable source, tests,
dependencies and workflow remain identical to that verified commit.

PR #8 remains Draft. Remote `main` was verified unchanged at
`65cf4b8cd23d932f031cfae91050df7bdb4f0503`. No merge, auto-merge, deployment, Stage 5B/5C work,
wallet posting, deduction or Outstanding implementation was performed.

## Known limitations for review

- No historical checkpoint scan, cross-rate or mid-month calculation.
- Missing aggregate/baseline-only period does not represent complete zero consumption.
- Unverified physical coverage and source metrology remain unresolved.
- Financial posting, Outstanding, corrections and final close explicitly excluded.
- Stage 5A remains an emulator/local simulation with the scope and metrology limits above.
  This continuation reviewed the API/transaction boundary and scheduling semantics, and verified
  concurrent configuration CAS and access revocation through the hosted emulator suite.
  Merge and deployment still require separate user authorization.

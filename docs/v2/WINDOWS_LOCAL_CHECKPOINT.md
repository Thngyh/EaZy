# V2 Windows local continuation checkpoint

**V2.0 follow-up:** this checkpoint records the 21 December worktree.
Later Windows CI, physical Android sessions, Spark Staging and the public
Web rehearsal are summarized in [current status](CURRENT_STATUS.md).
See the [Spark presentation runbook](SPARK_PRESENTATION_RUNBOOK.md).

21 December 2026 (Malaysia). **PARTIAL — local development candidate.**
Official branch `feat/eazy-v2-implementation`, PR #21, based on remote head
`883691daa7f67672bdd9cfd33f0abec71f8d0c4d`. The fresh Windows checkout used
the locked dependencies with Python 3.12.10, Flutter 3.47.8/Dart 3.13.7,
Firebase CLI 15.34.1, Node 24.14.0 and Java 21.0.12.1. The historical V2 source
manifest and implementation review retain their original scope.

## Local changes

- Reuse the existing bounded callback pacing for the Local simulator reading
  acceptance transaction. Authorization, idempotency and aggregation remain
  inside that transaction. The five-attempt SDK/repository budget and eligibility
  rules still apply. Physical ingestion and wallet transaction code are unchanged.
- Add two deterministic commit-abort cases covering one accepted reading,
  duplicate replay, exact cumulative usage, projection state and a visible
  exhausted 503 with unchanged state.
- Give post-startup HTTP assertions in the mocked Staging TCP test a five-second
  request timeout. Health probes retain their 0.5-second timeout and ten-second
  startup deadline. All original response assertions remain.

## Executed validation

| Scope | Windows result |
| --- | --- |
| Original non-emulator backend suite | 996 passed, 1 timeout; the TCP test also timed out on its individual rerun |
| Backend after TCP test change | 997 passed |
| Backend after telemetry change | 999 passed, 61 deselected |
| Flutter widget suite | 259 passed |
| Flutter Web release compilation with Local configuration | Built `apps/flutter/build/web` successfully; WASM/Cupertino font warnings reported |
| Ruff and mypy | Changed-file lint/format and all 83 typed source files passed |
| Original genuine Firebase emulator suite | 59 passed, 2 failed (one concurrent telemetry acceptance 503, one missing `g++`) |
| Post-change targeted concurrent telemetry trials | Five independent invocations passed the original assertions |
| Post-change broader genuine Firebase suite | 26 passed, 2 failed (concurrent telemetry 503 and Wallet approval trial 4) |

The repeat telemetry command initially deduplicated five identical test node
arguments into one executed test. Its single result is trial 1; trials 2–5 each
ran in a separate pytest process. All five results and the separate broader
suite result are retained. The original and broader Firebase runs included
the actual Auth, Firestore and RTDB demo emulators. The management device-binding
concurrency case passed in each broader run. The hardware C++
contract test remains locally blocked by the missing compiler.

## Remaining risks

The telemetry 503 recurred in the broader post-change run. The mitigation
preserves the bounded retry behavior but does not establish reliable concurrent
acceptance under all schedules. No independent pre-cleanup state was captured
for the failed telemetry trial. Firestore emulator logs include lock timeouts.
Wallet approval trial 4 returned `[200, 503]`; its pre-cleanup evidence retained
one ledger posting, balanced zero-sum entries and 500 sen available credit.
The test stopped before assessment. Historical Wallet and Device Binding
concurrency risks remain open.

The broader suite ran the original V2, telemetry, management and wallet test
files with their original assertions. All test failures remain recorded.
Current-month rate allocation, tariff verification and complex financial policy
remain pending. Windows browser UI and native Android device acceptance,
Staging/Production, and hardware still require their independent validation.

Private local evidence is in the sibling
`v2-windows-emulator-evidence-20261221-114051` directory. The original 61-case
emulator JUnit SHA-256 is
`d3899aaa3a46dbf99c55581252dfde2c6aad928d5ce0fee1582e5a601fa0ef93`;
the post-change 28-case JUnit SHA-256 is
`23b2043e6cd6c5cd95d0b0c2899b93cf2fb80720a32ceba1edbe27a6b7f4f42f`.
No external publish, remote PR mutation, deployment, real payment or hardware
operation was performed.

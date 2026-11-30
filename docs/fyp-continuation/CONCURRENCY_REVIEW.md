# Wallet and Device Binding concurrency review

30 November 2026 (Asia/Kuala_Lumpur). **LOCAL EMULATOR EVIDENCE; HISTORICAL RISKS OPEN.**

## Determination

A bounded retry-pacing mitigation is implemented and locally verified. This is
not a permanent-defect closure or financial/cloud/physical release approval.
The reviewed Wallet P1 repository implementation and its original 39 assertions
remain byte-for-byte unchanged. Account onboarding's separate pacing helper also
remains unchanged. Finance stays default-off and unavailable in Staging.

## Predetermined natural-contention comparison

Each cell used 50 fresh synthetic actor/resource sets, two concurrent callers,
actual Firebase Auth/Firestore transactions and pre-cleanup state capture. Source
revisions were exported by exact Git archive; historical branches/worktrees were
not changed. Each revision received a fresh owned emulator session; scenarios ran
in fresh Python processes. The candidate archive changed only the original test's
hardcoded REST port to its configured repository host/project, preserving every
assertion. Its production sources equal PR17.

| Source | Exact commit | Wallet pass / fail | Binding pass / fail |
| --- | --- | --- | --- |
| main | `15037f05be3bf746e841bfebe6fafb9a3f7cad0f` | 39 / 11 | 49 / 1 |
| PR13 | `b6e67dea18b014e2e702a56fd939c33260067a4b` | 44 / 6 | 47 / 3 |
| PR17 | `32c6f8772d58554f8ef08c248db00009112caab0` | 48 / 2 | 48 / 2 |
| pre-mitigation candidate | same PR17 production source | 37 / 13 | 48 / 2 |

All 400 trials remain recorded, including failures. No replacement trials or
injected faults were used in this matrix. All 400 captured minimal actual Auth
metadata and database results before synthetic Auth fixture teardown. Each
operation used at most five observed callbacks. A higher callback count on one
HTTP request can represent multiple repository operations, not a larger budget.

These are reliability observations, not controlled performance statistics or a
causal ranking of branches. The same production source (PR17/candidate) produced
different counts under different scheduling/load. All sources intentionally used
the current frozen Firestore SDK2.34.1 and CLI15.34.1, Firestore1.22.0, RTDB4.11.2
and Java21.0.13. Historical lockfiles are preserved; historical dependency
replication was not performed. No emulator was exposed outside loopback.

## What failed and what is established

- Main naturally exhibited read-phase `Aborted` followed by HTTP503. PR13's
  approved correction replays eligible callback aborts within the original total
  budget. Its passing mixed read/commit tests remain applicable.
- All four sources exhibited commit-phase `Aborted` exhaustion. Some paired
  requests each executed five callbacks and five aborted commits, then returned
  `[503,503]`. The real SDK's transactional loop retries commit aborts without a
  client pause, preserving its retry transaction ID/priority. Emulator provider
  logs contain lock-timeout/conflict classifications. This establishes observed
  contention and budget exhaustion; it does not independently establish the
  emulator's internal lock scheduling or identical behavior in cloud Firestore.
- Main binding trial7 returned `[503,503]`: zero ACTIVE bindings, zero assignment
  audits, point versions `[1,1]`, device version1, financial fingerprint unchanged.
  Successful binding outcomes enforce one ACTIVE binding, linked device/point,
  matching epoch/property/Owner, one audit and unchanged losing point.
- Wallet failures retained balanced/reconciled ledger, unique operation posting
  and nonnegative balances. A shared posting present beside a503 response can
  have been committed by its successful racer; the snapshot does not prove that
  the503 caller committed. A response alone never determines durable outcome.
- No begin/rollback errors were naturally observed. Injected begin, rollback,
  uncertain commit, exhaustion, access revocation and domain errors remain
  separately tested. No blanket retry or hidden503 was introduced.

The original collector exports binding counts/versions and a full-state digest.
In zero-binding failures it did not export all normalized pointer fields needed
for an independent full no-op equivalence check. Preserve this evidence limit;
do not promote a digest to a complete independent state reconstruction.

## Narrow correction

[run_contended](../../backend/src/eazy/management/contention.py) paces only replayed
WalletService callbacks and `DEVICE_ASSIGNMENT_CHANGED` operations before their
first document read. Four possible waits are25–50,50–100,100–200,200–400ms
(maximum750ms total). The repository/SDK still determines whether a callback is
eligible to execute again and owns the unchanged five-attempt budget.

This function never catches an exception, performs a new outer retry, changes
transaction timestamps/IDs, weakens authorization, or replays uncertain commits.
All related reads/writes still share the original transaction. Financial
arithmetic, ledger/idempotency records, pricing and denial audit rules are
unchanged. It adds at most750ms latency to affected contended operations.

Separate deterministic injected tests cover every four-failure read/commit
mixture, five-abort exhaustion, unchanged begin/rollback/uncertain/domain failure,
and client loss of a successful HTTP response with exactly-once replay. The
original39 regression cases are untouched. An89-case targeted group including
account remediation passed. Injected evidence is not natural reproduction.

## Separate post-correction fixed sample

The post-correction source snapshot is identified by complete manifest SHA256
`0dcd6cbd6bf55da7bec69f7920d1bc2bd4fdd1d13b313f203572b47ebb36f2de`.
Later tooling/UI additions are not covered by that earlier complete manifest;
final source manifests must identify them separately.

| Scenario | Planned indices | Complete evidence | Outcome |
| --- | --- | --- | --- |
| Wallet | 1–50 | 49 | trials2–50 all pass; trial1 remains observation-blocked |
| Binding | 1–50 | 50 | all50 pass |

Wallet trial1 completed the expected HTTP and financial checks but the observer
wrongly required Auth9099 while the second owned session used Auth11099. Its
Auth state was therefore not captured before teardown. The original result is
retained as **OBSERVATION_BLOCKED**, never replaced. Collector validation was
corrected to compare its explicit temporary owned-session manifest with the
actual loopback environment; guards reject cloud/public/mismatched targets.
Only the remaining Wallet indices2–50 ran after that diagnostic correction.

In99 complete trials, balanced immutable postings, identical successful duplicate
transaction IDs, same-key replay, `[200,409]` competing transfers, current binding
links/audits, and unchanged financial collections passed. Natural errors still
occurred: Wallet122 commit and5 read abort occurrences, Binding57 commit aborts.
Maximum callbacks per operation were4 and3 respectively. Thus the sample
exercised real retries; it did not merely avoid all contention. No unsafe
invariant was observed. Green samples alone do not close either historical risk.

## Evidence and reproduction

The [sanitized summary](Concurrency_Evidence_Summary.json) records exact source
commits, repository-file hashes, all failed trial indices, phase/budget counts,
per-cell evidence SHA256 and limitations. Full local commands, exit codes,
predeclared plans, source archives/hashes, JUnit, sanitized trial JSON and private
provider logs reside in `/tmp/eazy-fyp2-continuation-20261130`. Private logs,
credentials, queues, emulator exports and browser evidence are not Git content.
Temporary evidence retention is not a cloud acceptance or archival guarantee.

Run the collector inside the owned Local session, for example:

```sh
backend/.venv/bin/python scripts/emulator_session.py \
  --state /tmp/eazy-fyp2-new-evidence \
  --firebase-cli /workspace/EaZy/node_modules/.bin/firebase -- \
  backend/.venv/bin/python backend/tools/concurrency_evidence.py \
  --source-root /workspace/EaZy-fyp2 --revision VERIFIED_COMMIT_OR_MANIFEST \
  --scenario wallet --trials 50 --output /tmp/eazy-fyp2-wallet-new.json
```

Use a new evidence path and a declared plan. Do not overwrite failed results.
Different owned ports require the matching `--session-manifest`; original default
is9099. Original normal application configuration/security rules remain intact.
The wrapper installs and reads back the unchanged deny-all RTDB rules on its
explicit Local demo endpoint before running child tests. It never selects ADC.

The matrix initially stopped before PR13's first trial on transition preflight
EADDRINUSE. The completed main100 results were retained. The safe probe now uses
SO_REUSEADDR for closed sockets; an automated check proves an existing listening
socket still fails. Exact incident socket state was not captured, so TIME_WAIT
is a likely explanation, not a claimed verified diagnosis. No unrelated process
was killed. Supervisor exit0 means its work completed, not that every child trial
passed; per-cell child exits and all failures above are the test result.

## Remaining risk and continuation

Wallet and Device Binding remain **OPEN, locally mitigated**. Real cloud behavior,
network partitions/uncertain commits, production-scale load and physical control
are outside this evidence. Current full Local integration after the correction
passed40 genuine emulator tests and774 non-emulator tests; the earlier suite's
Wallet `[200,503]` failure is retained. Continue telemetry/browser and independent
software milestones; keep actual financial/cloud/physical release gates closed.

# EaZy V2.0 — Master Implementation Specification for Codex

**Date:** 13/12/2026 (Malaysia)  
**Project:** AI-Enhanced IoT Smart Electricity Usage and Cost Monitoring System with Abnormal Usage Detection  
**Repository:** `Thngyh/EaZy`  
**Status:** Consolidated product requirements and approved implementation direction; start with a read-only implementation plan. Not permission to edit, publish, deploy, migrate live data or operate physical hardware.  
**Authority:** User-confirmed decisions Q01–Q29, C01–C16, R01–R08, P01–P04, U01–U08 and F01–F04, interpreted in chronological order. This document supersedes conflicting earlier EaZy requirements. Preserve nonconflicting security and correctness constraints. Do not revive superseded features from old documents.

**V2.0 release update — 23 December 2026:** the approved V2 implementation,
multi-Property access, simulated TNB billing and manual outstanding payment are
integrated. The user subsequently approved dedicated Spark Staging with real
Firebase, email verification, Android push and PC-hosted services, followed by
a temporary scoped HTTPS Web presentation. Consult the
[current implementation status](CURRENT_STATUS.md),
[Spark runbook](SPARK_PRESENTATION_RUNBOOK.md), and the amendments below for the
current working requirements. The initial plan and dated evidence remain
historical; production deployment, live money and unqualified physical switching
remain outside this release.

## Approved billing and UI amendments — 21 December 2026

The user confirmed the following decisions during the subsequent implementation.
They supersede the conflicting wallet, pricing, settlement and display rules in
sections 5–8 and the earlier decision register.

- Treat each Owner-created Property as its own EaZy billing unit under its selected
  pricing category. Property physical size and meter type do not determine prices.
- The first effective price may start in the current Malaysian month. Use the
  first eligible reading after activation as a baseline. Earlier usage is excluded
  from billing; subsequent pricing changes start in a future month.
- Charge only verified, allocated electricity. Display gap and boundary evidence
  excluded from charges, without estimating unassigned energy.
- Remove manual Add/Deduct Balance adjustment from V2. Historical financial
  evidence remains readable under the existing access rules.
- An Owner may archive a Property with remaining Home Wallet credit. Preserve
  the exact wallet balance, bill and transaction history for Owner-only read
  access from Properties. Refund arrangements are made by the Owner outside EaZy.
  Existing active-tenancy, meter, outstanding-debt and pending-operation checks
  still apply; archived Properties are excluded from active charging and funding.
- Home Wallet top-ups and manual Personal-to-Home transfers add available credit.
  They do not automatically settle outstanding bills. Current eligible electricity
  continues to debit available Home credit. Month close creates the remaining
  liability as Outstanding with its seven-day deadline; it makes no further debit.
- The user selects one or more closed unpaid bills. Tenant pays from their own
  Personal Wallet; Owner pays from the Property Home Wallet. The entire selected
  remaining total is paid atomically or rejected without partial settlement.
  Outstanding and paid bills remain visible in the monthly bill list.
- Use simple consumer-friendly summaries, meaningful units and a grouped bill
  selection screen with a live total and clear confirmation. Put technical
  evidence in optional details and use framed, readable help/terms/privacy sections.
  Keep the existing yellow/white EaZy Flutter visual identity.

## 1. Instructions to Codex

Continue the existing EaZy project. Do not rebuild it or replace its technology stack. The objective is to simplify the product, consolidate existing capabilities, complete missing essential functionality and validate a single-property FYP demonstration. Use targeted Flutter and FastAPI/backend refactoring, not blanket rewriting. Prefer existing working services, UI components, data models and tests wherever compatible with this specification.

Start in Plan Mode / read-only. Inspect the actual local repository, worktree, uncommitted changes, branches, relevant documents, test baseline and remote ancestry. Identify exact source files and dependencies, the minimal compatible migration strategy, known risks, phased changes, tests and acceptance criteria. Preserve the user's work, legacy records and historical branches. Distinguish observed implementation from historical reports and intended requirements. Return the plan for explicit implementation approval. Do not interpret approval of F01–F04 as approval to edit or operate external systems.

After separate implementation approval, implement the agreed scope in dependency order with regression checks. No unauthorized commit, push, merge, PR mutation, production/staging deployment, Firebase IAM/rules relaxation, payment activation, real-user operation, live data migration, firmware upload or physical switching. When a tariff, financial policy, security invariant, migration case or hardware dependency cannot be verified, block only the affected operation, document the problem and continue unrelated approved work. Do not weaken tests or fabricate evidence to make a stage pass.

## 2. Product direction and simplification

EaZy is a smart electricity management application: monitoring is the foundation, AI-assisted insights differentiate it, and rental electricity management is the primary use case. Self-use remains supported. Preserve the six design principles: Simplicity, Progressive Disclosure, Role-Based Experience, Action-Oriented Design, Consistency and Accuracy.

Keep the original EaZy logo, yellow/white light-mode identity, minimalist consumer-oriented design, shared Flutter components and accessible native loading/focus/press feedback. Remove unnecessary page-transition animations and redundant navigation. Use natural, clear English. Do not show backend validation explanations, raw JSON, Firebase paths, internal binding epochs or technical identifiers unless directly needed for a user action. Necessary financial, privacy, data-quality and safety information remains visible. No new language, theme or independent preferences settings.

Use DD/MM/YYYY dates, HH:mm 24-hour times, HH:mm DD/MM/YYYY combined timestamps, RM with two display decimals, kWh for energy and a consistent W/kW display for power. Preserve exact internal timestamps, Malaysian calendar-month semantics, units and monetary precision. Missing data is not zero. No invented consumption, success, normal status, forecast, or supply confirmation.

## 3. Property and data model (F01)

Property is the only user-facing management, billing and monitoring unit. It may represent any independently measured scope, including a room, without adding a Property Type taxonomy. Required name; optional address. Property Usage = Self-use or Rental. Billing Mode = Monitoring Only or Prepaid. Self-use is always Monitoring Only; Rental supports both. No separate Postpaid mode. Pricing Mode is independent of Billing Mode.

**Approved internal implementation:** retain the necessary existing Monitoring Point entity as a system-managed one-to-one internal relationship with Property. Create/provision it automatically with Property creation using retry-safe consistency guarantees. No Owner/Tenant-facing Point picker, Point creation, Room/Unit creation, room assignment or extra management layer. Enforce one effective monitoring unit per Property at the backend, not merely by hiding UI. Never allow the user to create additional points through legacy endpoints. Preserve internal stable IDs where possible to reuse telemetry, wallet, pricing, alert, analysis and binding services. Retire obsolete user-facing Unit/Room and multi-point actions; preserve historical records and use compatible internal structures where justified.

Each Property can exist without a physical meter. At most one active meter per Property; prevent a meter from being concurrently bound to incompatible active scopes. Support authorized connection, replacement and disconnection with provenance and history retained. No independent Meter or Device Catalog page for ordinary consumers. Meter ID is an input for contextual connection, not sufficient proof of device ownership/authentication. Preserve secure provisioning and device credentials. Do not infer connectivity or power state from assignment alone.

Owner may have multiple Properties. A Tenant may have multiple active Properties, including across different Owners. Each Property permits only one active tenancy for that Tenant; multiple approved Tenants may share a Rental Property. Measure and charge Property usage once, not once per Tenant. Do not assert individual tenant energy consumption. Owner chooses Prepaid independently of tenant count; no automatic shutdown/disable/refund just because the last Tenant leaves.

For legacy data, inspect actual records first. A Property with multiple historical Units/Points must not be silently collapsed, merged, discarded, duplicated or assigned arbitrary financial ownership. Propose explicit migration or safe isolation for incompatible legacy records. Run dry-run/test migrations and prove uniqueness, access integrity, historical provenance and ledger conservation. No production migration authorized.

Mode conversion requires role, tenant, wallet, outstanding, device and historical dependency checks. Do not hide or destroy funded credit or liabilities. Preserve valid prior records. An unpriced or unbound Property can exist; no ungrounded estimates or charges.

## 4. Access, onboarding and tenancy

Reuse current account registration, verification, login/logout, reset, profile, identity/claims boundary and Owner/Tenant role controls. Authorization is enforced by the backend/current tenancy, not UI visibility. Preserve revocation and current access checks on reads, mutations, retries and stale sessions; no unauthorized cross-property access.

Owner onboarding: register/login → Add Property → contextual connection/pricing when ready → invite Tenant where applicable. Tenant onboarding: register/login → enter Join Code → Waiting for Approval → approved Property access. Use clear no-property, pending, rejected, loading, unavailable and permission states; no fabricated zero-filled dashboard. No access solely from having a code.

Retain implemented invitation security, expiry, usage limits and revoke mechanisms. Preserve existing code entropy and validation (inspected model accepts 32–64 characters; default 24-hour validity, allowed 1–168 hours); short six-character examples in older mockups do not override security. Keep copy/share through existing supported mechanism; do not reveal secret material unnecessarily. Owner approval targets the Property directly, with internal scope resolved automatically. Retain the per-Property active-tenancy guard; simultaneous active tenancies across different Properties and Owners are allowed. Tenant removal immediately revokes current Property access. No automatic Checkout Bill, refund or Home Wallet adjustment upon departure. Preserve Tenant Personal Wallet and own permitted history independently of tenancy.

Tenant cannot see other Tenants' names, count, IDs, contact information, Personal Wallets or private transaction metadata. Owner can manage authorized tenants and Home Wallet records but cannot view unrelated Personal Wallet data. Show Owner only necessary Tenant details: username, user ID, joined date, status and removal action. Shared usage and balance are not personal consumption/credit.

## 5. Navigation and Owner experience (U01–U08)

Owner primary destinations are **Home / Properties / Wallet / Tenants / Account**; Tenant primary destinations are **Home / Property / Wallet / Account**. Desktop uses the hamburger menu beside the EaZy logo and the full-width content area; mobile uses bottom navigation. Global EaZy logo returns to role Home without resetting session/state; bell opens the authorized Notification Centre. Back navigation retains context. Wallet and Owner Tenants are primary destinations. Reports, AI, Meter, Room and Point functions remain contextual. Secondary routes are contextual, not duplicated business implementations.

### Owner Home and Properties

- Owner Home shows only existing Property cards and Add Property. Needs Attention, meter issues and low-credit notices belong in Notifications.
- Properties: simple property list with one clickable entry per Property, appropriate mode, monitoring state, recorded usage and balance only if applicable. Add Property form: name, optional address, Self-use/Rental, Billing Mode only for Rental. No redundant View/Edit/Manage actions, setup wizard, Room, Point or tenant fields. Create then open Property Detail.
- Property Detail uses the Property name as its page title and shows current power, usage, estimated cost, analysis/status, Electricity Usage, Join Code for rentals, and Property Settings. Electricity Supply remains contextual for eligible Rental Prepaid Properties; wallets and the tenant directory have their own primary destinations.
- Property Settings: edit name/address/usage/billing mode, Pricing, Meter Connection (connect/replace/disconnect, status, last valid update as relevant), Archive Property. The No Meter Connected state may link to the same connection flow; no duplicate device management system. No raw technical configuration in routine consumer UI.
- Tenants is an Owner directory of active tenants with profile photos, names and their Properties. Join Code remains contextual to each rental for creating/copying codes, reviewing requests and managing access.
- Owner Home Wallet: Demo Balance, Top Up, current electricity charges, outstanding summary, Transaction History, Electricity Bills. Outstanding links to applicable bill, not a separate administration module.

### Electricity Usage (shared Owner/Tenant presentation)

Today / Week / Month, valid recorded kWh, estimated cost, usage trend, current power, Usage History, AI Insights and expandable Advanced Details (voltage, current, frequency, power factor and last updated where supported). No duplicate Reports module. Distinguish actual observed zero from unavailable/missing or partial data; show estimates, not guaranteed total electricity. Use existing components, role-specific permissions and actual API data.

## 6. Tenant experience and Account

Tenant Home and Property show the currently authorized Property list. Property has an Add Property action to enter a Join Code. Selecting a Property opens its scoped electricity overview and usage. The Wallet destination contains Personal Wallet and named prepaid Home Wallet entries for manual credit transfers and outstanding payments. Monitoring Only hides prepaid funding and control. Pending join requests display a Waiting for Approval state.

Personal Wallet has one canonical location: **Wallet → Personal Wallet**. Display personal Demo Balance, Top Up, manual Transfer and Transaction History. It remains accessible without a Property or in Monitoring Only; transfers require current authorized Prepaid access. No separate Personal Wallet card on Home.

Owner and Tenant Account follow the same Facebook mobile-inspired expandable menu pattern: unified icon/label/chevron rows, simple dividers, no empty categories, separate Log Out. My Profile for both, with editable name, optional photo, gender, date of birth and phone, and read-only email. Property and Wallet are primary navigation destinations. Settings and Privacy expands to Password and Security and actual supported Notification Settings. Help and Support expands to applicable Help Centre, Terms and Conditions, Privacy Policy and About EaZy. No standalone Preferences. Do not implement fake toggles or pretend unsupported help/security actions work. Header bell is the inbox, settings configure only supported delivery preferences. Critical system events remain recorded regardless of optional push preferences.

## 7. Wallet and Demo Payment (F02)

Retain Tenant Personal Wallet and shared Property Home Wallet. Owner has no Personal Wallet; may directly top up their authorized Prepaid Home Wallet even if no Tenant is active. Preserve appropriate existing manual funding paths without multiplying UI entry points. Personal-to-Home Transfer is manually initiated, authorized and atomic. No Auto Transfer, scheduled or balance-triggered wallet movement, or hidden automatic Personal Wallet debits. Automatic electricity billing and authorized Home Wallet settlement are separate from user-initiated transfers.

Use isolated simulated funds only. Provide a simple demo flow: Top Up → Confirm Demo Payment → verified result. Reuse existing top-up request/ledger/verifier protections; a trusted isolated simulation may produce the approval result without user switching to Test Admin. Never let ordinary clients self-approve, mint balances, bypass verified identity, change production wallet state or impersonate privileged verifiers. Confirm explicit environment gating and test both approval/rejection, replay and permission loss. Keep existing approved verification boundary rather than rewriting it for convenience.

Home Wallet Add/Deduct Adjustment is Owner-only, reason required, explicit confirmation and recent identity verification; retain immutable audit evidence. No unauthorized negative available balance, unrestricted debt deletion or modification of completed transactions. Keep integer-sen authoritative postings, Decimal calculation, atomic balanced ledger, immutable operation/evidence, transactional idempotency and retry/replay semantics. Preserve basic arrears-first allocation in existing supported funding paths. No auto-refund at Tenant exit. Complex adjustment/refund debt allocation, cross-period correction and disputes that are not approved are future improvements: fail safely on those cases rather than inventing policy.

Use one consistent Transaction History component with contextual wallet scope and pagination. Record top-up, transfer, electricity charge, settlement, refund and adjustments; keep both sides of a transfer traceable without exposing another Tenant's private records. Owner sees authorized shared entries; Tenant sees own personal history, own funding and permissible shared Property charges/adjustments, not other Tenants' private contributions/identities. Any privacy-filtered view must not pretend to be a complete reconciled statement. No separate Payment/Adjustment History modules.

## 8. Pricing and monthly billing (P01–P04)

Owner selects TNB Rate (Domestic General) or Custom Rate in Property Settings → Pricing. No actual TNB customer account, API, official bill upload, owner-entered official bill amount or external bill reconciliation. EaZy calculates its own independent bill from its own valid measurement and versioned tariff. Monitoring Only provides estimated costs without wallet creation, postings, outstanding or credit controls.

**Custom Rate:** Owner enters RM/kWh, not arbitrary executable formula. Cost = sum of eligible usage × applicable fixed rate. No TNB-specific extra components. Retain rate history. Existing Stage 5A supports future Malaysian month-start rates only; preserve this proven restriction for the initial demo unless a separately reviewed intra-month effective-date allocation is implemented. Pricing Mode changes effective next billing period. No backdating or retroactive rewriting of approved historical rates. This is a conservative implementation constraint; original product direction allowed Owner-selected dates, and arbitrary mid-month rate segmentation remains outside the initial approved slice.

**TNB Rate:** P01 A retains Energy Charge, Capacity Charge, Network Charge, Energy Efficiency Incentive (EEI), Retail Charge, AFA, KWTBB and SST. P02 B: during the month assess Energy + Capacity + Network − EEI. At monthly close calculate full bill including applicable Retail + AFA + KWTBB + SST. Component signs, exemptions, applicability and rounding follow verified source rules, not an old prototype table. Use one versioned server pricing engine for previews, assessments, monthly bill and applicable forecast cost. Tariff constants and AFA periods must be officially verified against authoritative TNB/ST/other competent published sources before enabling this mode; retain evidence URLs, effective dates, applicability assumptions and boundary/golden tests. A Property/submeter is not necessarily an official utility account. Do not fabricate values, treat historical EEI bands as marginal tiers without verification, or silently fall back to Custom if TNB data is unavailable. For the initial demo use approved Custom pricing when tariff verification is incomplete; mark TNB numeric calculation unavailable until resolved, not completed. Maintain verified tariff data centrally without requiring each Owner to enter every component or expanding into a commercial tariff-management platform.

Use Malaysian natural calendar months and valid, allocated cumulative kWh. Live measurements update upon accepted data; approved billing evaluates every one minute as a target, not a guarantee of fresh data or exact posting every minute. Use cumulative assessment difference, not independently rounding each tiny interval or subtracting previously collected instead of previously assessed amounts. For each valid checkpoint/period/tariff revision, derive cumulative cost using high-precision Decimal, apply verified monetary rounding and post only new assessed difference. Existing Custom preview uses precision 50 and ROUND_HALF_UP at whole-sen cumulative boundary. Preserve tariff-specific verified rounding where required. Atomically record assessment, evidence, financial effect and progress, including partially unpaid charges. No repeated charge after retries, retransmission, restart or lost response. Unverified/gapped/unallocated evidence cannot create invented charges. Do not backfill unknown periods as zero. Defer complex unresolved cross-period/late-correction cases with explicit provisional/blocked states.

**Month close:** calculate EaZy final internal bill from the same versioned formula, not the official TNB bill. Compare final charge against amounts collected and prior outstanding/evidence, never create a second liability for already-assessed charges. P03 A: automatically settle remaining difference from available Home Wallet; unpaid remainder becomes Outstanding Bill with seven-day payment deadline; refund verified excess collected to Home Wallet under approved simple same-period policy. No automatic use of Personal Wallet. Keep available credit and unpaid obligations distinct, nonnegative and auditable; do not silently discard measured valid debt. Preserve approved arrears-first funding and partial settlement. Complex multi-bill order and adjustment/refund interaction not yet approved are deferred, not assumed. Use immutable month-close evidence and idempotency. Seven-day deadline must have consistent persisted timestamps; exact inclusive time boundary is an implementation convention to document and test, not an already-approved special rule. Do not make a fresh seven-day deadline on duplicate processing.

P04 A: bill summary shows period, kWh, total electricity cost, amount paid, outstanding, due date/status when relevant. View Bill Details exposes actual component amounts, applied pricing policy and authorized settlement records. No independent tax/settlement dashboard. T&C must state TNB Rate use when selected, independent EaZy measurement/calculation, not an official TNB bill, Custom Rate, prepaid/settlement/overdue policies, simulated payment and appropriate privacy/safety disclosures. Proposed English clause: “When TNB Rate is selected, EaZy calculates electricity charges using the applicable verified TNB Domestic General Tariff. EaZy bills are independently calculated from recorded usage and are not official TNB bills.” This is draft product copy, not a legal compliance determination.

## 9. Low balance and supply control

Low balance notifications at RM15, RM10 and RM5 independent of any seven-day reference or AI model. RM0 triggers exhausted-credit handling. Recommended simple implementation: notify on downward threshold crossing, suppress duplicate events and re-arm a threshold after balance rises above it; if one change crosses several thresholds, define a consistent non-spam convention in the plan. This is implementation guidance, not an additional user-selected policy. Accurate available balance determines alerts even without any usage history. Estimated remaining duration is advisory and shown only when reliable data and pricing support it; no seven-day minimum solely for these alerts.

Only Rental Prepaid supports automatic and manual supply control. Zero available credit or overdue unpaid EaZy bill beyond its seven-day deadline triggers automatic stop. No Auto Transfer attempt before cutoff. Manual Owner Stop/Restore appears in Property Detail Electricity Supply section with recorded reason and confirmation. Recharge does not clear an explicit Owner Stop. Restoration requires available balance > RM0 (no RM10 minimum), applicable overdue obligations cleared, no safety lock or Owner Stop, and verified safe conditions. Manual Restore may clear authorized Owner Stop only when other conditions permit. Safety lock dominates all other actions. Monitoring Only/Self-use does not perform credit-based or manual control. A positive balance is necessary, not sufficient. Do not expose power-on action that bypasses restrictions.

Preserve desired/pending/acknowledged/unknown distinctions, command freshness, authorization, retry/idempotency and safety interlocks. Offline is not off. A successful API request is not confirmed physical supply. Never claim physical state unless independently supported. AI cannot issue control or financial instructions. Overdue enforcement in this FYP is restricted to a safe demonstration load, not a recommendation or authorization to cut occupied-premises electricity.

## 10. AI and Notifications

U07 approves three AI Insights sections: Usage Forecast, Unusual Usage and Energy Insights. Reuse existing rule-based high power, sudden increase and sustained high usage detection for immediate alerts, existing statistical history analysis (median/MAD and weekday checks) and existing learned forecasting pipeline. Missing/stale reporting is device/data quality, not unusual usage. This hybrid implementation is the recommended reuse strategy following the user's Rule-based question, not a mandate to develop new models. No AI chatbot, LLM service or paid API. Do not claim rule-based logic itself is a trained model or a detected spike proves danger/theft/appliance identity.

Current source `analysis/model.py` sets MIN_DAYS=42 and MAX_DAYS=90, features lag1/lag7/previous-seven mean, compares baselines and ridge regression. Preserve validated split/evaluation and honest selected method/date. Forecast target is next unobserved eligible day, not guaranteed total household demand. No forecast shown as real if history insufficient. Distinguish short-history descriptive estimates from learned predictions; do not lower training gates merely for a demo. Add estimated remaining credit duration only on defensible usage/cost evidence; no unsupported extrapolation or guarantee. Explicitly labelled isolated synthetic history can showcase AI independently, never mix it with measured house-model evidence. AI remains advisory only.

Property Detail displays analysis status and the Notification Centre shows important alerts; no “normal” assertion without valid analysis. Use plain language: No unusual usage detected, Unusual usage detected, More usage history is needed, Usage analysis unavailable. Technical scores/model coefficients remain in evaluation/documentation, not routine UI.

One Notification Centre with scoped recipient read/unread/history/deduplication, click-through to existing contextual destinations. Both authorized roles receive relevant unusual usage, RM15/10/5, exhausted credit, supply stop/restore (confirmed state where claimed), outstanding/overdue, meter offline/recovery and shared adjustment events. Owner receives join requests; Tenant receives own approval/rejection and own wallet top-up notifications. No private contributor leakage. Preserve existing durable notification intent and mock delivery; real FCM not required for current FYP, never imply mock equals real delivery. No inactive or unauthorized recipient access.

## 11. Property deletion (F03)

Support safe Owner-only archiving through Property Settings with property-name context, clear confirmation/cancel and server-side current dependency review. Require active tenants removed, meter disconnected and outstanding obligations settled before archiving. Remaining Home Wallet credit is retained as approved above. Stop safely when dependency evidence is unknown. Preserve necessary historical consumption, bill, financial, security and audit records. Archived Property no longer appears in normal active lists; a read-only Archived Properties list provides authorized Owner access to retained credit and bill/transaction history. Refunds are arranged directly by the Owner. Physical erasure/retention duration and exceptional financial disposal are not authorized. Recheck dependencies atomically against concurrent funding/binding/approval. Present success only once archiving commits.

## 12. Hardware and demonstration boundary

Retain ESP32 + PZEM-004T, OLED, RTC, MicroSD offline buffer, authenticated Wi-Fi/HTTPS telemetry, FastAPI, Firebase Auth/Firestore/RTDB and Flutter. Preserve validation, device identity, active binding, source provenance, epochs/checkpoints, plausible cumulative measurement, replay prevention, ACK/retry, offline recovery, timestamp correctness and data quality. The FYP physical target is one powered house model with verified actual readings driving an isolated Demo Balance, then approved safe test-load cut-off and restoration. PZEM measures; it is not an actuator. Verify appropriate hardware/actuator/interlocks and observed state independently before physical testing. Do not edit safety flags, invent relay pins, upload firmware or switch mains without separate hardware validation and user authorization. Experimental data remains ineligible for real-money billing. No occupied-premises, production deployment or real payment operation. Distinguish synthetic test, measured telemetry, demo posting and physical confirmation in code, UI and evidence. Use clearly labelled test rate/starting balance if needed to demonstrate thresholds on a small actual load; do not fabricate energy or accelerate measured readings.

## 13. Repository gap analysis and implementation phases (F04)

Read-only remote reference checked on 13/12/2026: PR #20 `fix/flutter-uiux-consistency` at `ef62585bfbb4d84764c513372b72e8bbcdf121ad`; compare against PR #18 `17002aeffab82e2da15d7cd4b027f7d4f5b43f30` returned ahead 2, behind 0. PR #19 `3deb6295b8d5ecfc0240938e16d64f792b6a2971` is the intermediate base. PR #20 remains draft; actual local source may differ. Do not blindly checkout/reset or merge remote branches. Historic PR20 report records 945 backend tests, 45 Firebase tests, 223 Flutter local tests, 10 responsive and 4 account/prepaid browser checks, 49 firmware host tests, Android APK build and exact-head CI success; native Android operation and real hardware remain unverified. These are reported historical results, not newly executed tests.

| Area | Action | Key source / verified gap at reference |
|---|---|---|
| Accounts / security | RETAIN, modify UI | `apps/flutter/lib/auth/`, `backend/src/eazy/accounts/`; keep current claim/role boundaries |
| Shared design | RETAIN / MODIFY | `apps/flutter/lib/design/`; existing date, scroll and branding corrections |
| Navigation | MODIFY / MERGE | `product/product_shell.dart` still uses Overview/Properties/Monitoring/Finance/More on mobile |
| Property / tenancy | MODIFY / REMOVE legacy user actions | `management/models.py`, `service.py`, `api.py`, Flutter `management/management.dart`; independent Unit/Point and scope selection remain |
| Meter / telemetry | RETAIN / adapt scope / COMPLETE | `telemetry/`, management binding, `firmware/`; retain internal point and existing evidence |
| Wallet | RETAIN / MODIFY / COMPLETE | `wallets/service.py`; transfer/ledger/re-auth/topup verifier present, integrate isolated posting and arrears; remove Auto Transfer surfaces/logic |
| Pricing | COMPLETE existing service | `pricing/service.py` has non-posting Custom subtotal, TNB_UNVERIFIED; implement verified full formula and ledger billing |
| Control | COMPLETE / MODIFY | `demonstrations/control.py` uses fixture credit and simulated acknowledgement; no real cutoff proof |
| AI / notifications | RETAIN / COMPLETE UI/event wiring | `analysis/model.py`, `alerts/`, `notifications/`; 42-day model, mock inbox, new credit/due/control events needed |
| Removal | COMPLETE | PR20 `property_deletion.dart`, management deletion-status service; currently read-only |

Phase 0: verify active workspace, baseline and exact-file plan; approval gate. Phase 1: enforce Property/internal-point one-to-one, membership, invitation, binding, mode lifecycle and removal policies. Phase 2: verify tariff parameters; implement existing pricing/ledger integration, one-minute differential demo deductions, monthly bills, arrears and simple settlement. Phase 3: approved demo payment, credit alerts and deterministic simulated control integration; separately validate safe actual test-load path when authorized. Phase 4: consolidate Flutter role navigation, all contextual views, Account/Wallet and shared design. Phase 5: connect AI, monitoring reports and notification flows. Phase 6: authorized physical model integration and evidence, with simulation fallback clearly labelled if blocked. Phase 7: full applicable regression, runbook, documentation and review artifacts. Reorder minimal dependent work if the verified local code warrants it; report changes and reasons. Do not create duplicate architectures just to fit phase labels.

## 14. Acceptance criteria and test evidence

- Existing applicable authentication, privacy, security, financial and telemetry assertions remain intact; add tests for changed approved behavior. No weakening assertions to pass. Verify Owner/Tenant navigation, back/brand actions, mobile/desktop, consistent formats, mode-specific UI, no duplicates or unsupported controls.
- Property create/retry creates exactly one internal point; legacy user endpoints cannot add points; meter binding/replacement/history and unique per-Property tenancy constraints; join expiry/use/revoke, approval/removal and cross-property/role denial; safe mode conversion/removal and preservation of records under races.
- Manual topup/transfer/adjustment and verified isolated demo approval, privacy, concurrent/replayed operations, failed/pending cases, no Auto Transfer, no unauthorized credit creation; current access enforced at posting. One charge per Property regardless of tenant count; no Personal Wallet automatic deduction.
- Verified Custom and TNB test vectors, threshold/fractional boundaries, version/effective dates, missing evidence, cumulative rounding, partial debt, replay/restart, one-minute evaluation, monthly close, no duplicate debt/refund, seven-day overdue and valid recovery. If tariff or unsupported policy blocks cases, report blocked explicitly; do not mark full billing PASS.
- Low balance thresholds independent of AI; no repeated spam; Owner Stop persists after funding, no unsafe restore, zero/overdue control only Prepaid, offline/unknown/pending states honest, physical confirmation only with evidence. Real measurement/demonstration evidence isolated from synthetic fixtures and real-money records.
- AI honest history and source/selected method, deterministic alerts and device faults distinct, no fabricated normal/forecast or model authority, notification scope/read-state/deduplication and no unapproved external delivery.
- Run applicable backend, real Firebase Emulator, Flutter analysis/tests/build, browser responsive journeys, firmware host/build and authorized physical validation. Distinguish APK compilation from actual native operation and simulation from actual hardware operation. Record exact refs, commands, executed pass/fail counts, limitations and blocked tests. Provide changed-file summary, migration review, requirement traceability, test/evidence report and FYP demonstration runbook. No claim of production readiness.

## 15. Explicit exclusions and bounded unresolved details

Excluded/removed: standalone Rooms/Points/Meter/Finance/Reports/Preferences management; additional meters per Property; simultaneous multiple Properties per Tenant; Auto Transfer; Checkout Bill; official TNB bill integration; extra AI models/chatbot; dark mode/language selector. Defer real payment, withdrawal, commercial refunds/disputes, multi-property allocations, complex late/cross-period corrections, unresolved debt/refund/adjustment allocation, advanced exports, actual FCM and production hardware deployment. Core correctness/security/authorization/replay protection is not deferrable.

Outstanding implementation gates (not reasons to restart requirements questionnaires): verified tariff numerical rules and current AFA evidence; safe handling of incompatible legacy multi-point records; confirmed actual local workspace and known Wallet/Device Binding concurrency risks; physical actuator/hardware validation; exact threshold coalescing and due-time conventions; any unsupported financial policy case. Document and test simple conventions without claiming they are prior explicit decisions. If material ambiguity requires policy approval, isolate and report it; do not invent a financial, security or safety rule. Arbitrary intra-month Custom segmentation and shortened-history forecasting are not part of the initial mandatory demo. Hybrid AI reuse is a recommended implementation direction based on existing capabilities, with U07 presentation approved; do not expand model scope.

## 16. Decision precedence and sources

F01 internal point 1:1, F02 trusted isolated demo verification, F03 safe removal with history retained, F04 targeted refactor: all explicitly agreed. U01–U08 all A. P01 A (full tariff + T&C), P02 B (base minus EEI live), P03 A (automatic Home settlement), P04 A (summary/details). R02 cancels C03 Auto Transfer only; keep both wallets and manual transfers. R04 replaces external TNB reconciliation with EaZy internal monthly close; R03/R05 retain overdue/manual controls only Rental Prepaid, R07 Owner direct top-up, R08 and U03/U04/U05 govern Wallet/Account and Preferences. C09 removes RM10 restoration minimum. C10/C11 preserve shared balance on exit and Owner-controlled Prepaid irrespective of tenants. C12 preserves invitation security. C16 resolved by F04, with internal point choice F01. Earlier suggestions that conflict with these decisions are obsolete.

Remote reference sources (read-only review; use exact current local evidence during Phase 0):
- https://github.com/Thngyh/EaZy/pull/20
- https://github.com/Thngyh/EaZy/pull/19
- https://github.com/Thngyh/EaZy/pull/18
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/backend/src/eazy/management/models.py
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/backend/src/eazy/management/service.py
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/backend/src/eazy/wallets/service.py
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/backend/src/eazy/pricing/service.py
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/backend/src/eazy/analysis/model.py
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/backend/src/eazy/demonstrations/control.py
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/firmware/config/hardware_assumptions.hpp
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/docs/BILLING_SPECIFICATION.md
- https://github.com/Thngyh/EaZy/blob/ef62585bfbb4d84764c513372b72e8bbcdf121ad/docs/STAGE_5A_SPECIFICATION.md
- https://github.com/Thngyh/EaZy/blob/17002aeffab82e2da15d7cd4b027f7d4f5b43f30/docs/fyp-continuation/M5_ADVISORY_ANALYSIS_AND_NOTIFICATIONS.md

**End of master specification. Start with the read-only plan; stop for explicit implementation approval.**

# EaZy FYP — UI/UX Corrections, Consistency Improvements and GitHub Delivery

## 1. Mission

You are working on my existing EaZy Flutter application.

**Your objective is to implement the seven confirmed UI/UX corrections, verify them through actual tests and local application execution, then commit and push the changes to GitHub.**

Repository: `https://github.com/Thngyh/EaZy`

Reference:

- Draft PR #19
- Branch: `feat/software-internal-stabilization`
- Known commit: `3deb6295b8d5ecfc0240938e16d64f792b6a2971`

First inspect the remote repository and local working directories. Verify the latest authorized source before making changes.

Preserve uncommitted changes, existing worktrees, the original development branches, and historical PRs.

Do not rebuild the application from scratch.

## 2. Issue 1 — Add Delete Property Action

Current problem:

The Owner's Properties interface has Create and Edit actions, but the Edit Property interface does not provide a Delete option.

Required changes:

1. Add a **Delete Property** action inside the existing Edit Property interface.
2. Make the action visually distinguishable as destructive.
3. Use a confirmation dialog before deletion.
4. Clearly identify the property being deleted.
5. Allow the user to cancel without changing anything.
6. Require valid Owner authorization and ownership checks.
7. Check for associated rooms, monitoring points, device bindings, active tenants, financial records and audit history.
8. Inspect existing backend deletion/archive contracts before implementing anything.
9. Never silently cascade-delete financial history, tenant records, device history or audit data.
10. If deletion is restricted by active dependencies, explain the reason clearly in the UI.
11. Update the property list and navigation state after a successful deletion.
12. Handle failures, stale state and repeated requests safely.

Implement the required backend behavior only where it is consistent with existing approved data-lifecycle and security contracts.

If the current system lacks an approved safe deletion contract for a particular property state, implement the supported portion and clearly report the blocked case rather than inventing a destructive data policy.

Do not alter Wallet balances, billing history or financial semantics.

## 3. Issue 2 — Burger Menu Shadow Rendering

Current problem:

When the user scrolls the Burger Menu downward, selects a lower menu item, and scrolls back upward, hover or selection shadows can appear incorrectly over fixed bottom elements.

This causes visual clipping and layering defects.

Required changes:

1. Inspect the existing Drawer / Burger Menu implementation.
2. Identify the affected scrolling container, shadows, overlays and z-order.
3. Ensure scrollable menu items and their shadows are clipped appropriately.
4. Keep fixed footer or bottom navigation elements visually separated.
5. Ensure shadows scroll with their owning elements rather than floating over fixed content.
6. Preserve intended hover, selected and focus states.
7. Test mouse, touch and keyboard interaction.
8. Test both desktop and mobile layouts.
9. Avoid hiding legitimate focus indicators.
10. Do not remove all shadows indiscriminately merely to conceal the rendering defect.

Acceptance criteria:

Scrolling should never cause a menu item's shadow to appear incorrectly over fixed UI elements or outside its intended clipped region.

## 4. Issue 3 — Consistent Date and Time Formatting

Current problem:

Many dates and timestamps show unnecessarily verbose timezone information, such as Asia/Kuala_Lumpur, GMT+8 or full timezone names.

This makes the application difficult to read.

Required changes:

Introduce a consistent presentation policy for user-facing date and time values.

Use the following display formats:

**Detailed date and time:**

`23:49 06/12/2026`

**Date only:**

`06/12/2026`

**Time only:**

`23:49`

Formatting rules:

- Use a 24-hour clock.
- Use `DD/MM/YYYY`.
- Use zero-padded day, month, hour and minute.
- Do not show seconds unless the screen specifically requires them.
- Do not display timezone identifiers in ordinary user-facing timestamps.
- Select the appropriate format based on context.
- Prefer date-only for historical list grouping where time is unnecessary.
- Prefer time-only for time-focused UI elements.
- Use full date and time for important events, transactions, alerts or audit entries where both are relevant.
- Respect the intended Malaysian local-time presentation.
- Preserve the actual timestamp, timezone-aware parsing, UTC storage and chronological ordering internally.
- Never change billing cycles, audit semantics, or timestamp calculations merely to shorten display text.

Inspect all relevant screens:

- Dashboard
- Properties
- Rooms
- Monitoring points
- Electricity monitoring
- Usage history
- Reports
- Wallet and transaction history
- Alerts
- Notifications
- AI analysis
- Account information
- Owner/Tenant management

Prefer reusable formatting utilities rather than scattered duplicated formatting logic.

Add appropriate date/time tests, including midnight, month/year boundaries and timezone conversion.

## 5. Issue 4 — Normalize Unknown Status Text

Current problem:

The Monitoring Point UI displays inconsistent spellings and casing, including `UNKNOW`, `Unknow` and lowercase variations.

Required changes:

Use the single canonical user-facing label:

**Unknown**

Important:

- The correct English spelling is `Unknown`, not `Unknow`.
- Apply consistent capitalization across Monitoring Point screens and relevant shared UI components.
- Use this label when a monitored value or state is genuinely unknown or unavailable.
- Do not render missing readings as zero.
- Preserve meaningful distinctions such as Offline, Disconnected, Abnormal and Stale when these represent different verified states.
- Do not change backend status enums, API contracts or business logic just to alter display text.
- Use a shared display formatter or status mapping where appropriate.

Add regression tests for null, missing, unsupported and unknown states.

## 6. Issue 5 — Remove Overscroll Stretch / Elastic Effect

Current problem:

When the user scrolls to the bottom of a page and continues dragging, the UI appears to stretch or pull beyond its boundary.

Required changes:

1. Inspect the current scrolling physics and global ScrollBehavior.
2. Identify whether Android overscroll stretching or another custom animation causes the effect.
3. Remove the undesired overscroll stretch and elastic effect.
4. Apply a consistent solution across the main application pages.
5. Preserve ordinary scrolling, nested scrolling and accessibility.
6. Do not accidentally disable intentional pull-to-refresh behavior or scrollbars.
7. Verify the behavior on Android Emulator and Flutter Web.

Acceptance criteria:

Dragging beyond the top or bottom boundary should not visibly stretch, distort or pull the application layout.

## 7. Issue 6 — Consistent EaZy Logo and Home Navigation

Current problem:

The Home page contains the EaZy name and logo, but other pages do not consistently display the same branding in the upper-left corner.

Required changes:

1. Reuse the existing EaZy logo and branding assets.
2. Display a consistent EaZy logo and wordmark in the upper-left header area of every applicable application screen.
3. Maintain consistent positioning, spacing and size.
4. Keep the logo/header appropriately fixed while page content scrolls.
5. Make the logo clickable or tappable.
6. Clicking the logo must navigate to the correct home/dashboard page for the authenticated role.
7. Preserve Owner/Tenant authorization and route guards.
8. On unauthenticated screens, return to the appropriate public entry screen without bypassing authentication.
9. Prevent duplicate logos in nested layouts.
10. Preserve back navigation, SafeArea, responsive layouts and accessibility.
11. Use semantic labels and an adequate tap target.
12. Avoid redesigning the existing EaZy branding.

Prefer a shared application shell/header instead of duplicating logo widgets across many screens.

## 8. Issue 7 — Remove Language Switching

Current problem:

The UI contains language-selection functionality that is not required for the current FYP scope.

Decision:

**EaZy will not offer user-selectable languages in the current version.**

Required changes:

1. Remove the language selector from Settings, menus and other visible locations.
2. Remove language-switching actions and unnecessary language-preference UI.
3. Keep English as the single application display language for this version.
4. Do not leave broken routes, empty settings sections or dead buttons.
5. Inspect whether language-related state or configuration can be safely simplified.
6. Preserve framework localization functionality that is technically necessary for Flutter widgets and date formatting.
7. Avoid unrelated dependency removals or large architectural changes.
8. Update tests and user-facing documentation accordingly.

Do not remove unrelated accessibility or regional date/time functionality.

## 9. UI Scope Restriction — Do Not Redesign Yet

I have also identified a separate concern:

**The interface may feel cluttered and difficult to understand for a first-time user.**

However, this is currently a discussion item, NOT an approved redesign request.

For now:

- Do not reorganize the entire information architecture.
- Do not remove existing business features.
- Do not redesign the Home Dashboard.
- Do not rename major modules.
- Do not change the navigation architecture beyond the seven approved fixes.

You may conduct a read-only UI/UX audit and prepare a separate proposal covering:

- First-time user comprehension
- Visual hierarchy
- Information density
- Navigation clarity
- Owner versus Tenant cognitive load
- Progressive disclosure
- Empty-state guidance
- Dashboard priorities

Document these findings separately as suggestions.

**Do not implement the proposed larger redesign until I explicitly approve it.**

## 10. Testing and Verification

Do not stop after making code changes.

Perform applicable verification:

1. Flutter analysis.
2. Dart formatting.
3. Relevant existing unit and widget tests.
4. New regression tests for all seven changes.
5. Backend and Firebase Emulator tests where the Property Delete implementation changes data behavior.
6. Existing Owner/Tenant navigation and authorization tests.
7. Responsive layout checks.
8. Actual Flutter Web execution when available.
9. Actual Android Emulator execution when available.
10. Screenshots or other visual evidence demonstrating the corrected layouts.

Verify:

- Property Delete authorization and confirmation.
- No unintended data loss.
- Correct menu shadow clipping.
- Date and time display consistency.
- Canonical `Unknown` labels.
- No overscroll stretch.
- Global logo navigation.
- Language selector removal.
- No regression in Owner/Tenant workflows.

Record actual test results, failures and environmental blockers.

## 11. GitHub Delivery

After implementing and validating the corrections:

1. Confirm the latest approved PR #19 source and preserve the original working state.
2. Create a new, separate development branch, for example:

   `fix/flutter-uiux-consistency`

3. Commit the validated changes with meaningful commit messages.
4. Push the development branch to `Thngyh/EaZy`.
5. Create a new **Draft Pull Request** targeting `feat/software-internal-stabilization`, so the changes can be reviewed on top of PR #19.
6. Include a checklist of all seven issues.
7. Include test results and before/after visual evidence where available.
8. Identify any partially completed or blocked items.
9. Include a separate read-only UI/UX clutter assessment.

Do not merge PRs automatically.

Do not push directly to `main`.

Do not rewrite or force-push existing branches.

Do not deploy to Firebase Staging or Production.

Do not touch physical ESP32/PZEM hardware or activate live payment and electrical switching.

## 12. Final Delivery Report

Provide:

- New Git branch name
- Exact commit SHA
- Draft PR URL
- Files changed
- Summary of each of the seven fixes
- Actual tests executed and results
- Android/Web visual verification status
- Remaining risks or blockers
- Separate UI/UX improvement recommendations awaiting approval

## Final Execution Instruction

Proceed autonomously with all seven approved fixes.

Inspect the existing implementation before editing.

Preserve the project architecture and verified behavior.

Prioritize maintainability, consistency, security and real user experience.

Fix the actual underlying UI defects instead of merely hiding symptoms.

Commit and push the validated work to GitHub, then create the Draft Pull Request.

**Do not implement a broad UI/UX redesign until I explicitly approve it.**
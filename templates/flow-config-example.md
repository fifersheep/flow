# Flow config (.flow.md) — copy to a repo root and edit

verify: {{e.g. flutter analyze && flutter test}}
verify-app: {{optional outcome-check command}}
setup: {{optional dependency install for fresh checkouts, e.g. flutter pub get}}
artifacts-dir: docs/tasks
worktrees: {{e.g. .worktrees/<branch>}}
tracker: {{optional, e.g. linear — omit for no ticket-status sync}}

## tracker-status
<!-- optional; omit the section for the defaults shown. Use the tracker's own
     status NAMES, not types — "In Progress" and "In Review" are usually the
     same type. See templates/tracker-sync.md -->
- start → In Progress
- pr-open → In Review
- merged → Done

## platforms
<!-- optional; for a monorepo with several platforms. Omit the section and
     verify/setup/verify-app above run for every task, as one command each.

     With it, the top-level verify/setup/verify-app (if set) still run first
     as the cross-cutting checks, then each in-scope platform's own. A task's
     platforms are settled at setup (workflow.md `platforms:`) and widened by
     the diff: a changed file under another platform's paths adds that
     platform, and a changed file no platform or `ignore` claims adds them
     all. paths: comma-separated dir prefixes or globs.

- android
  - paths: android/
  - setup: cd android && ./gradlew dependencies
  - verify: cd android && ./gradlew testDebugUnitTest
- ios
  - paths: ios/
  - verify: cd ios && xcodebuild test -scheme App -destination 'platform=iOS Simulator,name=iPhone 16'
- web
  - paths: web/, packages/ui/
  - verify: npm --prefix web test
  - verify-app: npm --prefix web run e2e
- ignore
  - paths: docs/, *.md
-->

## domain-agents
<!-- zone → implementer agent; omit section to implement inline -->
- {{lib/ui/ → bee-ui}}

## on
<!-- optional; phase name → shell command, run ONCE when a task enters that
     phase. Phases: setup, research, planning, plan-review, implementation,
     code-review, reporting, wind-down, complete.

     The command runs from the repo root with FLOW_PHASE, FLOW_PREV_PHASE,
     FLOW_TASK, FLOW_TITLE, FLOW_MODE, FLOW_BRANCH, FLOW_WORKTREE,
     FLOW_TICKET_ID, FLOW_TASK_DIR and FLOW_REPO set. Side effects only: a
     failure is reported to you and dropped, never fatal, and never a gate.

     .flow.md is checked in, so anything here runs automatically for anyone who
     runs flow in this repo. Keep machine-specific commands out of it.

     "Open the new worktree in my editor" doesn't belong here: press e on the
     flow rail (or run /flow-code) when you want it, and t (or /flow-term) for
     a terminal there. -->
- {{implementation: osascript -e 'display notification "flow: plan approved"'}}
- {{complete: gh pr view --web}}

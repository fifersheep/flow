---
task: monorepo-platform-baseline
title: Platform-aware baseline and verify checks for monorepos (android / iOS / web), scoped to the platforms a ticket touches
ticket:
ticket-id:
tracker-synced:
mode: full
phase: complete
branch: flow/monorepo-platform-baseline
worktree: .worktrees/flow/monorepo-platform-baseline
created: 2026-12-01
updated: 2026-12-01
---

## Next action
Complete. Merged via PR #20. Follow-ups are in report.md.

## Decision log
- 2026-12-01 mode: full. The user asked for it, and the work has design questions (config shape, platform detection, mapping a ticket to platforms).
- 2026-12-01 Q: main has no .flow.md; which config? A: reuse flow/bin-parked-task's .flow.md and commit it on this branch.
- 2026-12-01 Q: where does platform scope come from? A: declared at setup (ticket or description) and widened by the diff at implement/review. Shared or unmapped paths run all platforms.
- 2026-12-01 Q: how are platforms configured? A: a `## platforms` section in .flow.md, one block per platform with paths, setup, verify and verify-app. Top-level verify: stays the always-run, cross-cutting check.
- 2026-12-01 Q: show platforms in the UI? A: no, text only for now (workflow.md, Next action, report). No band, pane or Herdr changes and no screenshot retakes; can be a follow-up.
- 2026-12-01 Q: how does setup settle platforms? A: infer from the ticket's labels and title or the description, announce it, and ask only when unclear.
- 2026-12-01 critic: 4 Blocking (a widened platform got no setup or baseline; renames; a git failure narrowed silently; no .flow.md recorded a green that ran nothing), all fixed in plan.md
- 2026-12-01 gate 1: plan approved by user
- 2026-12-01 gate 2: merge approved by user (PR #20)
- 2026-12-01 learnings: two CLAUDE.md additions approved (skills call scripts via their base directory; templates/ also holds shared contracts)

## Progress
- [x] 1. Commit this repo's .flow.md (89b4653)
- [x] 2. Resolver plus tests (hooks/flow_platforms.py, tests/test_flow_platforms.py) (4e2eb60)
- [x] 3. Templates (config example, workflow, ticket, plan) (10f1446)
- [x] 4. Skills (start, implement, review, report, wrap, shape) (499d968)
- [x] 5. Docs plus version 0.15.0 (ea44c59)

## Deviations
<!-- record at the moment they happen, never reconstructed later -->
- 2026-12-01 task 4: added `templates/platforms.md`, a shared contract for running setup, verify and verify-app (resolver call, output lines, widening and late-baseline steps), modelled on `templates/tracker-sync.md`. Implement, review, report and wrap reference it instead of each repeating the recipe, so the "skills are wired" grep checks for `flow_platforms.py` OR `templates/platforms.md`, and `--base` lives in the contract.
- 2026-12-01 task 4 (recorded late; caught in review): the plan recorded an added platform's first verify as its late baseline. The contract instead runs setup first, then, only if that verify is red, re-runs it in a temporary worktree at the merge base and records that as the late baseline. A first run on the changed code can't tell a regression from a red baseline; the merge-base run can.
- 2026-12-01 wording: the plan's `scope: all (no --platforms given)` prints as `scope: android, ios, web (all: no --platforms given)`. It names the platforms and is still visible; tested.

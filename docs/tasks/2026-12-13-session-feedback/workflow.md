---
task: session-feedback
title: Each flow session leaves feedback on the workflow; /flow retro turns recurring feedback into skill changes
ticket: none. Scott's request 2026-12-13, after a bee-topia flow session
ticket-id:
tracker-synced:
mode: full
platforms:
phase: research
branch: flow/session-feedback
worktree: .worktrees/flow/session-feedback
created: 2026-12-13
updated: 2026-12-13
---

## Next action
Research. Baseline (scope: none, no platforms configured): the `run` line passed. unittest 284 OK, node herdr 38 pass, `claude plugin test` 38 pass, version 0.16.0 consistent. No setup command. Inputs: the two seed files in ~/dev/flow/feedback/ (main checkout, untracked); skills/flow-wrap, skills/flow, hooks/flow_validate.py, hooks/flow_events.py.

## Decision log
- 2026-12-13 mode: full (Scott)
- 2026-12-13 Q: a separate stage after wind-down, or part of it? A (proposal Scott accepted when he said "Yes"): part of wind-down, because a write after the merge would break the rule that the record closes with the merge. Session feedback goes to an inbox; `/flow retro` proposes skill changes only for problems that recur.
- 2026-12-13 two seed feedback files were written by two bee-topia sessions to ~/dev/flow/feedback/ in the main checkout (untracked), one per finished task. They are the first inbox entries and a research input.
- 2026-12-13 the dead `flow/bin-parked-task` worktree was binned by Scott: worktree removed, branch kept at 2423c34, never pushed.

## Progress
<!-- replace this comment with one checkbox per plan task; keep this heading (never add a second ## Progress) -->

## Deviations
<!-- record at the moment they happen, never reconstructed later -->

---
task: session-feedback
title: Each flow session leaves feedback on the workflow; /flow retro turns recurring feedback into skill changes
ticket: none. Scott's request 2026-12-13, after a bee-topia flow session
ticket-id:
tracker-synced:
mode: full
platforms:
phase: plan-review
branch: flow/session-feedback
worktree: .worktrees/flow/session-feedback
created: 2026-12-13
updated: 2026-12-13
---

## Next action
Plan review: dispatch flow-plan-critic on plan.md (one pass), revise for Blocking findings, then gate 1.

## Decision log
- 2026-12-13 mode: full (Scott)
- 2026-12-13 Q: a separate stage after wind-down, or part of it? A (proposal Scott accepted when he said "Yes"): part of wind-down, because a write after the merge would break the rule that the record closes with the merge. Session feedback goes to an inbox; `/flow retro` proposes skill changes only for problems that recur.
- 2026-12-13 two seed feedback files were written by two bee-topia sessions to ~/dev/flow/feedback/ in the main checkout (untracked), one per finished task. They are the first inbox entries and a research input.
- 2026-12-13 the dead `flow/bin-parked-task` worktree was binned by Scott: worktree removed, branch kept at 2423c34, never pushed.
- 2026-12-13 research found that `fifersheep/flow` is PUBLIC, so feedback holding project details must never be committed there.
- 2026-12-13 Q: where does the feedback inbox live? A: in a user folder outside every repo, `~/.local/share/flow/feedback/` (Scott). The two seed files were moved there from the untracked `~/dev/flow/feedback/`, and that folder was removed.
- 2026-12-13 Q: what does `/flow retro` produce? A: it groups the inbox, shows each recurring problem with its evidence, and for the ones the user picks writes a ready-to-paste `/flow start …` description in general terms. Flow changes then go through Flow, gate 1 included (Scott).
- 2026-12-13 Q: should agents tag workflow friction as it happens? A: yes, with `[flow]` lines in the decision log or Deviations. Wind-down assembles the feedback from those tags plus the record (Scott).

## Progress
<!-- replace this comment with one checkbox per plan task; keep this heading (never add a second ## Progress) -->

## Deviations
<!-- record at the moment they happen, never reconstructed later -->

---
task: session-feedback
title: Each flow session leaves feedback on the workflow; /flow retro turns recurring feedback into skill changes
ticket: none. Scott's request 2026-12-13, after a bee-topia flow session
ticket-id:
tracker-synced:
mode: full
platforms:
phase: wind-down
branch: flow/session-feedback
worktree: .worktrees/flow/session-feedback
created: 2026-12-13
updated: 2026-12-13
---

## Next action
Wind-down: save this task's feedback (Scott: save), mark complete, push, merge PR #22, clean up.

## Decision log
- 2026-12-13 mode: full (Scott)
- 2026-12-13 Q: a separate stage after wind-down, or part of it? A (proposal Scott accepted when he said "Yes"): part of wind-down, because a write after the merge would break the rule that the record closes with the merge. Session feedback goes to an inbox; `/flow retro` proposes skill changes only for problems that recur.
- 2026-12-13 two seed feedback files were written by two bee-topia sessions to ~/dev/flow/feedback/ in the main checkout (untracked), one per finished task. They are the first inbox entries and a research input.
- 2026-12-13 the dead `flow/bin-parked-task` worktree was binned by Scott: worktree removed, branch kept at 2423c34, never pushed.
- 2026-12-13 research found that `fifersheep/flow` is PUBLIC, so feedback holding project details must never be committed there.
- 2026-12-13 Q: where does the feedback inbox live? A: in a user folder outside every repo, `~/.local/share/flow/feedback/` (Scott). The two seed files were moved there from the untracked `~/dev/flow/feedback/`, and that folder was removed.
- 2026-12-13 Q: what does `/flow retro` produce? A: it groups the inbox, shows each recurring problem with its evidence, and for the ones the user picks writes a ready-to-paste `/flow start …` description in general terms. Flow changes then go through Flow, gate 1 included (Scott).
- 2026-12-13 Q: should agents tag workflow friction as it happens? A: yes, with `[flow]` lines in the decision log or Deviations. Wind-down assembles the feedback from those tags plus the record (Scott).
- 2026-12-13 plan critic (one pass): 3 blocking, all fixed in plan.md. (1) The project name came from the worktree folder, which is the slug; now from the git common dir. (2) `evidence` read HEAD history, which a squash merge erases; now the task branch, else "history unavailable". (3) Bash refusals were attributed to the launch checkout; now `block()` gets the decision's root and logs repo + branch. Advisories adopted: context built in `block()` under the swallow, lazy git, temporary HOME in tests, feedback as step 1(b) so no renumbering, tag after the date, `save` replaces `path`, no-duplicate rule, retro records consumed files, CLAUDE.md layout, AC9 scrubs this record. Dropped: `list`.
- 2026-12-13 gate 1: plan approved by user
- 2026-12-13 gate 2: merge approved by user
- 2026-12-13 [flow] wind-down: the first real `evidence` run, on this task, listed lines that merely mention [flow] (a Q line, a Progress item). Q: fix in this PR or later? A: in this PR, as a gate-2 change with no new review round, then straight back to wind-down (Scott).

## Progress
- [x] 1. Refusal log
- [x] 2. flow_feedback.py (evidence, save)
- [x] 3. Feedback template + wind-down step 1(b)
- [x] 4. [flow] tagging
- [x] 5. /flow retro
- [x] 6. Docs, descriptions, version bump
- [x] 7. Scrub this task's record (AC9)
- [x] 8. Gate-2 fix: the [flow] section matches only `- <date> [flow] …`

## Deviations
<!-- record at the moment they happen, never reconstructed later -->
- 2026-12-13 [flow] task 1: `scripts/demo/shoot.py` left unchanged. Its `blocked` shot drives a real signed-in Claude session, and a temporary HOME would sign it out. A demo run adds one real line to the refusal log, which is harmless.
- 2026-12-13 the tagged-gate test planned under task 4 landed in task 1's commit, in `TestRefusalLog`, which already had the fixture.
- 2026-12-13 [flow] task 7: scrubbing the working copy was not enough, because the record is committed from setup, and a PR shows every commit on the branch. Before the first push, the unpushed branch history was rewritten (filter-branch over main..HEAD, this task folder only; the final tree is unchanged).
- 2026-12-13 [flow] reporting: `git push -u … && gh pr create …` in ONE Bash command was refused. The validator checks the whole command before any of it runs, so the push hadn't happened yet. Running the push and the PR create as separate commands worked. flow-report step 2 could say "push, then create the PR in a separate command".

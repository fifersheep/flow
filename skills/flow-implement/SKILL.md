---
name: flow-implement
description: Flow phase 5 (implementation). Normally invoked via /flow. Executes plan.md task-by-task with per-task commits and live progress/deviation tracking in workflow.md.
---

# Flow — implement

Before the first task: copy plan.md's task list into workflow.md `## Progress`
as unchecked boxes (one per plan task), if not already there — replace the
template's placeholder comment under the EXISTING heading; never add a second
`## Progress`.

Per plan task, in order:
1. Implement exactly what the task says. TDD where the task has testable
   logic: failing test → minimal code → green.
2. Run the task's verification step from plan.md.
3. Tick the task in `## Progress` and bump `updated`.
4. Commit the code and the tick together (`git add <files> <task dir> &&
   git commit -m "<type>: <plan task title>"`), so workflow.md never trails
   the code it describes. The tick carries no sha: the commit subject finds
   it.

**Deviations:** the moment reality diverges from plan.md (extra file, changed
approach, dropped step), record one line in `## Deviations` — in the same
turn, not later. When the cause is Flow itself rather than the task (a step
that didn't fit, a check you had to skip), tag it after the date:
`- YYYY-MM-DD [flow] …` — wind-down's workflow feedback is built from these
lines, so the friction survives a compaction. Big divergence (approach invalidated, scope grew) → stop,
set `phase` back to `planning`, tell the user why.

**Delegation:** if `.flow.md` maps the task's file zone to a domain agent,
dispatch that agent with: the plan task text verbatim, the worktree path +
branch, and "report files touched + verification output". The agent doesn't
commit: verify its report against `git diff`, then tick and commit both as
above. Otherwise implement inline — one coherent
context beats a fleet.

When every Progress box is ticked: run the project verify per the plugin's
`templates/platforms.md` — scope from workflow.md `platforms:`, `--base` the
default branch, so the diff can widen it (an `added:` platform gets its
setup, a Deviations line and a late baseline before its result counts). Set
`phase: code-review`, update `Next action` (quote the `scope:` line),
commit the task folder (`git add <task dir> && git commit -m "<slug>: implementation" -- <task dir>`; nothing to commit is fine), announce, invoke the `flow-review`
skill.

Resume: on entry, trust `## Progress` — start at the first unticked task.

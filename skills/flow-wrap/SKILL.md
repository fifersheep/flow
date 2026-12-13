---
name: flow-wrap
description: Flow phase 8 (wind-down; also the lite-mode wrap). Normally invoked via /flow. Learnings capture + workflow feedback to a private inbox + marks the task complete ON THE BRANCH, pushes, then merge + cleanup — so the completion marker rides in the original PR, never a follow-up.
---

# Flow — wrap

## Lite mode entry (arriving from code-review)

Gate 2 hasn't run yet — run it first, in miniature:
1. Append a `## Quick report` section to workflow.md: 3–6 lines — what
   changed, verify output (pasted, run per the plugin's
   `templates/platforms.md`; with `## platforms`, its `scope:` line and the
   platforms skipped), deviations if any.
2. Open the PR (or present the local merge) as in flow-report step 2 —
   commit the task folder and push first.
3. Ask approve-merge / request-changes. On approval append
   `- YYYY-MM-DD gate 2: merge approved by user`, THEN set
   `phase: wind-down` and commit the task folder (`git add <task dir> && git commit -m "<slug>: gate 2" -- <task dir>`; nothing to commit is fine).

## Wind-down (both modes)

**Order matters: everything that touches a repo file — learnings AND the
`phase: complete` marker — is committed to the task branch BEFORE the merge, so it
all rides in the original PR. Never open a separate "mark complete" follow-up PR.**

1. **Learnings and workflow feedback.** Two kinds of lesson, two destinations.

   a. **Project learnings.** Review the task for durable lessons about the
      project: a gotcha hit twice, a correction the user made, a convention
      discovered. For each, propose a concrete diff to CLAUDE.md, a domain
      skill, or memory — ONE at a time, user approves each. No approval → no
      edit. Zero lessons is a valid outcome; never invent one. Repo-file
      learnings (e.g. CLAUDE.md) are committed to the branch; memory lives
      outside the repo.

   b. **Workflow feedback.** How Flow itself went on this task. Gather the
      facts first:

          python3 <this skill's base directory>/../../hooks/flow_feedback.py evidence --task <task dir>

      It prints the task's `[flow]` lines, Deviations, gate lines, phase
      transitions (backward moves marked) and the validator's refusals. Draft
      the file from the plugin's `templates/feedback.md`: each item cites
      that evidence, and anything you can't back up is marked
      "(recollection)". About Flow only — project lessons went in (a). Nothing
      worth saying → write nothing, say so in one line, and move on.
      Otherwise show the whole draft and ask ONE question: save / edit / skip.
      On save, pipe the draft into

          python3 <this skill's base directory>/../../hooks/flow_feedback.py save --task <slug>

      — never the Write tool. It saves to the private feedback inbox outside
      every repo (`$FLOW_FEEDBACK_DIR`, else `~/.local/share/flow/feedback/`)
      and refuses an inbox inside a git work tree. Feedback names private
      projects: it is **never committed**, to this repo or any other. A refusal
      for an existing file means this task already left feedback (a deferred
      merge re-entered wind-down): leave it, or `--replace` if the user asks.
      `/flow retro` reads the inbox later.
2. **Close the record on the branch.** Set `phase: complete`, final `updated`
   bump, and commit ALL wind-down repo changes (approved learnings + this
   marker) to the task branch — commit the task folder (`git add <task dir> && git commit -m "<slug>: complete" -- <task dir>`; nothing to commit is fine), plus
   the learnings' files — then push (`git push`; no remote → no push). This is
   the last commit before the merge, so the PR carries the finished task
   record. The validator reads the record at the PR's head (or at the branch,
   for a local merge) and refuses the merge until it says `complete` with a
   gate-2 line: an unpushed marker is a refused merge.
   **Merge deferred?** Commit the learnings, leave `phase: wind-down`, and skip
   to cleanup without removing the worktree. When the user does merge, do this
   step then — set `complete`, commit, push — right before the merge.
3. **Merge** per the gate-2 decision (merge PR / local merge to the default
   branch) — the PR now includes the learnings and the completion marker. If the
   user chose not to merge yet, skip the merge and go to cleanup. Once the merge
   has landed, move the ticket to the `merged` status per the plugin's
   `templates/tracker-sync.md` and announce the result — never write it to
   workflow.md: the record closed with the merge, and a write after it is the
   follow-up commit this order exists to avoid. No merge → no move; the
   ticket stays where it is.
4. **Cleanup.** `git status` must be clean; remove the worktree if one was
   created; delete the merged branch if the user agrees; verify nothing
   uncommitted is stranded. The task folder stays forever as the record.
5. **Tracker drift check.** With a tracker configured and a merge landed,
   the `merged` move must have succeeded, and `tracker-synced` must have said
   `pr-open` before it. Anything else — an earlier sync that failed, a status
   renamed mid-task, the `merged` move failing — is reported to the user as a
   one-line "ticket <id> is at <X>, expected <Y> — move it by hand" at
   wind-down, alongside the artifact paths. This is the last chance to catch
   it, so never skip it.

Announce completion with the artifact paths and any drift note.

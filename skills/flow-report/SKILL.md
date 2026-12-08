---
name: flow-report
description: Flow phase 7 (reporting, full mode). Normally invoked via /flow. Writes report.md with real evidence, opens the PR, then holds at gate 2 for merge approval.
---

# Flow — report (gate 2)

1. **Write `report.md`** from the plugin's `templates/report.md`:
   - Changed vs plan — from plan.md tasks + Progress.
   - Deviations — copy workflow.md `## Deviations`, expand each with why.
   - Evidence — paste the ACTUAL verify output and outcome-verification
     results captured in review. Re-run (per the plugin's
     `templates/platforms.md`) rather than claim from memory. With
     `## platforms`, lead with the resolver's `scope:` line, then list which
     platforms ran, which were added by the diff, and which configured
     platforms were skipped as out of scope — so the reviewer of the PR
     knows what CI alone covers.
   - Follow-ups — advisory review findings + anything deferred.
2. **Open the PR** (`gh pr create` if a remote exists; otherwise present the
   description and note the merge will be local). First
   commit the task folder (`git add <task dir> && git commit -m "<slug>: report" -- <task dir>`; nothing to commit is fine) and push the branch (`git push -u origin <branch>`):
   the validator refuses `gh pr create` while the task folder is
   uncommitted or the branch is unpushed, so the PR carries the record. Description generated from
   the artifact trail: intent (plan.md), approach summary, deviations, test
   evidence, links to the task folder artifacts. Once it is open, move the
   ticket to the `pr-open` status per the plugin's `templates/tracker-sync.md`
   and record `tracker-synced` (skipped silently with no tracker or no
   `ticket-id`; a failed move is recorded and announced, never fatal). On a
   gate-2 iteration the ticket is already there — don't re-move it.
3. **Gate 2.** Present to the user: report.md path, PR link, one-paragraph
   summary. Ask approve-merge / request-changes (AskUserQuestion). Changes →
   step the phase BACKWARD to `implementation` (a backward transition is
   always legal; the `reporting` lockdown blocks code edits by design —
   never work around it), make the change, re-verify, come forward through
   `code-review` (the prior reviewer pass stands for small visual/constant
   tweaks; re-dispatch only if logic changed), update report evidence, commit the task folder, push,
   ask again. Iterate as many times as the user needs.
4. **On approval** (never before): append
   `- YYYY-MM-DD gate 2: merge approved by user`, set `phase: wind-down`,
   update `updated` + `Next action`, commit the task folder (`git add <task dir> && git commit -m "<slug>: gate 2" -- <task dir>`; nothing to commit is fine),
   announce, invoke the `flow-wrap` skill.

The validator blocks `wind-down` without the gate-2 line, and blocks code
edits during `reporting`. Fix the process, never the guardrail.

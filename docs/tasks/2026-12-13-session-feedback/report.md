# Report: session feedback

## Changed vs plan
All 7 [plan](plan.md) tasks are done, and ACs 1–9 are met (see [review](review.md)).

- **The validator logs every refusal** (`hooks/flow_validate.py`). One JSON line goes to `~/.cache/flow/refusals.jsonl` with `ts`, `repo`, `branch`, `tool` and `reason`. Logging runs only on a refusal, inside `block()` under a swallow, so it can never change an outcome. The test suite logs to a throwaway HOME.
- **`hooks/flow_feedback.py`** has two subcommands:
  - `evidence` gathers a task's `[flow]` lines, Deviations, gate lines, phase transitions (backward moves marked, from the task branch's history) and its refusals;
  - `save` is the only way a feedback file is written. It goes to `$FLOW_FEEDBACK_DIR`, else `~/.local/share/flow/feedback/`. It refuses an inbox inside a git work tree (failing closed) and a second file for the same task.
- **Wind-down step 1** became "Learnings and workflow feedback". Part (a) is the old project learnings. Part (b) drafts the feedback file from `templates/feedback.md`, asks one question (save / edit / skip), and saves through the script. No steps were renumbered.
- **`[flow]` tags.** `templates/workflow.md` and `flow-implement` ask for a `[flow]` tag after the date on lines about Flow itself.
- **`/flow retro`** (`skills/flow-retro`, routed from `skills/flow`) does four things:
  - groups the inbox into problems and keeps those that two or more tasks reported;
  - prints scrubbed `/flow start` descriptions for the problems the user picks;
  - records each retro in the inbox's `retros/` folder, so nothing is proposed twice;
  - writes to no repo.
- **Docs:** README, `reference.md` (a new "Workflow feedback" section), `design.md` (principle 8: why this adds no phase), the CLAUDE.md layout, both descriptions. **Version 0.17.0.**

## Deviations
1. **`scripts/demo/shoot.py` is unchanged.** Its `blocked` shot drives a real signed-in Claude session, and a throwaway HOME would sign it out. A demo run adds one real line to the refusal log, which is harmless.
2. **The tagged-gate test landed in task 1's commit**, in `TestRefusalLog`, which already had the fixture it needed. The plan listed it under task 4.
3. **The unpushed branch history was rewritten for AC9** (tagged `[flow]`). This repo is public, the task record is committed from setup, and a PR shows every commit. So cleaning the working copy wasn't enough. `filter-branch` over `main..HEAD`, touching this task folder only, removed another project's ticket ids and task slugs from the earlier commits. The final tree is unchanged, and the branch had never been pushed.
4. **Gate-2 change, approved by Scott.** The first real `evidence` run, on this task's own record, listed lines that merely mention `[flow]`. The section now matches only a tag right after the date. A test with two distractor lines covers it and fails on the old code. The fix is one regex, so there was no new review round.

## Evidence
**After the gate-2 fix:** `unittest` 312 OK, Herdr 36/36, `claude plugin test` 38 pass, `check_version_bump.py main` 0.16.0 → 0.17.0. `evidence` on this task now lists exactly its 4 tagged lines.

Full output is in [review.md](review.md) ("Verify after the fixes", "Outcome verification"). Scope: none (no platforms configured).
```
python3 -m unittest discover tests   → Ran 312 tests … OK   (baseline 284)
node --test tests/herdr/*.test.mjs   → pass 36, fail 0
claude plugin test .                 → 38 pass, 0 fail
check_version_bump.py                → ok: version 0.17.0 consistent across manifests
check_version_bump.py main           → ok: 0.16.0 → 0.17.0
claude plugin validate .             → passed, with the same 2 warnings as main
```

Outcome checks, on real tasks in a private project and with throwaway homes:
- **`evidence`** shows a backward move and 2 entries into reporting for a merged task whose branch still exists. For a squash-merged task with its branch gone, it shows "history unavailable".
- **`save`** writes to the default inbox. It refuses a second file for the same task, and refuses an inbox inside a checkout without creating anything.
- **A refused Write** logs one line with the right repo and branch.
- **A hand walk of `/flow retro`** over the two real inbox files gives:
  - 2 recurring problems: gate 2 lacks a path for "check it hands-on first" or "approve once a small agreed change is in", and harnesses and side resources live outside the record;
  - 3 things that recur as working;
  - 11 singletons;
  - an example description that names no project.

## Follow-ups
- **Run the first real `/flow retro`** once the plugin is updated. The hand walk suggests the two recurring problems above as the first candidates.
- **The recurrence threshold** (two tasks) and whether singletons should expire are left open for Scott after the first few retros (plan Assumptions).
- **No dedicated test for the PR-step attribution** (review advisory 3). It is a one-line change that uses the checkout `pr_actions` already returns.

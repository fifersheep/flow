# Plan: session feedback

## Intent
Every Flow task ends by leaving a short feedback file on how the workflow went, built from evidence in its record. The file goes to a private inbox outside every repo. A new `/flow retro` reads the inbox and turns problems that recur into general `/flow start …` task descriptions. Flow then improves from repeated evidence, not from one session's impression.

## Acceptance criteria
- [ ] **AC1** `skills/flow-wrap/SKILL.md` step 1 becomes "Learnings and workflow feedback", in two parts: (a) the existing project learnings, then (b) workflow feedback. The step numbers stay as they are, so the step references in `tests/test_skills.py` and `templates/tracker-sync.md` still hold. Part (b):
  - runs `flow_feedback.py evidence`, drafts the file from `templates/feedback.md`, and shows the whole draft in one question (save / edit / skip);
  - writes nothing when there is nothing to say;
  - saves only through `flow_feedback.py save`, never the Write tool;
  - says the file goes outside every repo and is never committed.

  `tests/test_skills.py` asserts that (b) comes after (a) and before "Close the record on the branch", and that it holds the never-committed wording.
- [ ] **AC2** `python3 hooks/flow_feedback.py evidence --task <task dir>` prints, under headings:
  - the task's `[flow]`-tagged lines;
  - its Deviations;
  - its gate lines;
  - its `phase:` transitions, with the backward ones marked and the entries into `reporting` counted;
  - validator refusals logged for the task's repo and branch on or after its `created` date.

  Transitions come from the history of the `branch:` named in its front matter when that branch exists, and otherwise from HEAD. When the history has at most one version of the file (a squash merge, a deleted branch), it prints "history unavailable". Tests use fixture repos: one with each kind of evidence, a squash-merged one with the branch deleted, and one with no evidence.
- [ ] **AC3** `python3 hooks/flow_feedback.py save [--project <p>] --task <slug>` reads the file from stdin.
  - It writes `<inbox>/<today>-<p>-<slug>.md`. `<inbox>` is `$FLOW_FEEDBACK_DIR`, or by default `$HOME/.local/share/flow/feedback/`. It creates the folder if needed and prints the path.
  - It exits 2 with a message, writing nothing, when the nearest existing ancestor of the inbox is inside a git work tree. The check runs with `GIT_DIR` and `GIT_WORK_TREE` cleared.
  - It exits 2 when a file for the same project and slug already exists, so a deferred merge that re-enters wind-down doesn't write a second file. `--replace` overrides that.
  - `--project` defaults to the folder name of the main checkout: the parent of `git rev-parse --path-format=absolute --git-common-dir`. Run from a worktree, it gives the main repo's name, not the worktree's.

  All of these are tested.
- [ ] **AC4** Every validator refusal appends one JSON line (`ts`, `repo`, `branch`, `tool`, `reason`) to `$HOME/.cache/flow/refusals.jsonl`.
  - `repo` is the git common dir of the root the refusal was about: the target's checkout for Write/Edit and for shell writes, the cwd's checkout for PR/merge steps.
  - Repo and branch are computed only inside `block()`, under the same swallow as the write, so an allowed tool call costs no extra git call.
  - If building the context or writing the line fails, the refusal still exits 2 with the same message. The log rolls over to `.1` past 1 MB.
  - `tests/test_flow_validate.py`'s `run_hook` uses a temporary `HOME`, so the suite never writes the real log.

  Tested: a Write refusal, a shell refusal from a worktree (logged with the worktree's branch), an unwritable cache, and a context failure.
- [ ] **AC5** `/flow retro` is routed by `skills/flow/SKILL.md` to a new `skills/flow-retro/SKILL.md`. That skill:
  - reads the inbox files and earlier retro records (`<inbox>/retros/*.md`);
  - groups items into problems, where "recurs" means reported by two or more distinct tasks (deduped on `project` + `task`);
  - shows a problem an earlier retro already actioned only when it's reported again in a file not listed in that retro record, marked "reported again after <date>, flow <version>". The user judges whether the fix held;
  - lets the user pick;
  - for each pick, prints a `/flow start …` description in general terms: no project names, ticket ids, people or project file paths. The description tells the task its record will be public, so it must cite inbox evidence in those same general terms;
  - writes the retro record (problems, picks, the inbox files each problem consumed, the flow version) to `<inbox>/retros/<date>.md`;
  - writes nothing to any repo.

  `tests/test_skills.py` asserts the route, the scrub wording and the public-record warning.
- [ ] **AC6** `[flow]` tagging is asked for where friction gets recorded: the comments in `templates/workflow.md` and the Deviations paragraph in `flow-implement`. Both say the tag goes **after** the date (`- 2026-12-13 [flow] …`), so the gate parsers still match. A test checks that a tagged gate line still passes the validator's gate check.
- [ ] **AC7** Docs and descriptions are updated:
  - `templates/feedback.md` defines the format. Required front matter: `project`, `task`, `mode`, `flow-version`, `date`, `outcome`. Then the sections Friction, Missing step, Worked, Idea, each item with its evidence.
  - Also updated: the README command table, `docs/reference.md` (inbox location and override, the privacy rule, `/flow retro`), `docs/design.md` (why this adds no phase), the CLAUDE.md layout list (`flow_feedback.py`, and `templates/` now also holding files written outside repos), and the descriptions in `flow-wrap`'s front matter and `plugin.json`.
- [ ] **AC8** The version is 0.17.0 in all three fields, and `.flow.md` verify passes.
- [ ] **AC9** This task's own record is public, so before the PR it meets the rule it sets: no ticket ids, task slugs, PR numbers or design details from other projects. The project name may stay, since earlier public records already name it.

## Approach
- **One helper script does the mechanical parts, and the skills hold the judgement.** `hooks/flow_feedback.py` has two subcommands:
  - `evidence` gathers the record's facts;
  - `save` is the only way a feedback file gets written. Resolving the location, refusing a repo, creating the folder and the no-duplicate rule all happen in one call, so the skill can't skip the check.

  Retro reads the few small inbox files directly, so `list` is dropped. The pattern follows `flow_platforms.py`, which the skills call as `<base dir>/../../hooks/…`.
- **The validator logs inside `block()`**, its single chokepoint. Each caller passes the root its decision was about, and `block()` derives repo and branch lazily, all under `try/except Exception: pass`. A logging bug can't fail the validator closed, and can't turn a refusal into an allow. Evidence matches refusals on repo and branch, not on root, so a refusal in a worktree and one in the main checkout are attributed correctly.
- **Feedback is part (b) of wind-down step 1, not a new step**, so no step is renumbered.
  - It runs before the record closes, so the evidence branch still exists, and before cleanup removes the worktree.
  - The file lives outside the repo, so it doesn't touch the rule that the record closes with the merge.
  - It applies to lite mode too, since `flow-wrap` serves both modes.
- **Retro keeps every inbox file.** A problem reported in January and again in March counts as recurring. Retro records note which files each actioned problem consumed, so nothing is proposed twice.
- *Alternatives:*
  - A separate post-merge stage would write after the record closes (rejected in research).
  - An inbox in the flow repo would leak project details, since the repo is public (rejected by Scott).
  - Retro editing skills directly would skip gate 1 (rejected by Scott).
  - A `list` subcommand (dropped by the critic as YAGNI).

## Assumptions & open questions
- [answered 2026-12-13] The inbox is `~/.local/share/flow/feedback/`, outside every repo (Scott).
- [answered 2026-12-13] Retro outputs general `/flow start` descriptions for the problems the user picks (Scott).
- [answered 2026-12-13] Agents tag workflow friction with `[flow]` as it happens (Scott).
- [answered 2026-12-13] The feedback step is part of wind-down, not a new phase. Scott accepted the proposal.
- [assumed] One question approves the whole draft, not one item at a time. Both seed files and the design doc's "Ceremony creeps back" rule point that way.
- [assumed] The override is the env var `FLOW_FEEDBACK_DIR`, not `userConfig`. Skills can't read `userConfig`; only the mod reads it (`hooks/mod/register.tsx:193`).
- [assumed] The refusal log goes in `~/.cache/flow/`, next to `herdr-board.json` (`hooks/flow_herdr.py:249`). It is loss-tolerant, with a 1 MB rollover.
- [assumed] "Recurs" means reported by two or more distinct tasks. Two tasks in the same project still count.
- [assumed] The project name is the main checkout's folder name, from the git common dir. The worktree's folder name would be the task slug (critic).
- [assumed] A bare dotfiles repo using `--work-tree=$HOME` can't be detected without its `GIT_DIR`. The docs say so, and point at `FLOW_FEEDBACK_DIR`.
- [assumed] Retro doesn't decide automatically whether a fix held. It shows reports that came after an earlier retro, with their flow version, and the user judges. Nothing in the record links a proposed description to a shipped fix (critic).
- [open — Scott, after the first few real retros] Whether the threshold of two is right, and whether singleton items should expire.

## Tasks
1. **Refusal log.**
   - Files: `hooks/flow_validate.py`, `tests/test_flow_validate.py` (temporary `HOME` in `run_hook`), `scripts/demo/shoot.py` (temporary `HOME` for its `blocked` shot, if it calls the real hook).
   - Verify: `python3 -m unittest tests.test_flow_validate`.
2. **`flow_feedback.py`** (`evidence`, `save`).
   - Files: `hooks/flow_feedback.py`, `tests/test_flow_feedback.py`.
   - Verify: `python3 -m unittest tests.test_flow_feedback`.
3. **Feedback template and wind-down step 1(b).**
   - Files: `templates/feedback.md`, `skills/flow-wrap/SKILL.md`, `tests/test_skills.py`.
   - Verify: `python3 -m unittest tests.test_skills`.
4. **`[flow]` tagging.**
   - Files: `templates/workflow.md`, `skills/flow-implement/SKILL.md`, a tagged-gate test in `tests/test_flow_validate.py`.
   - Verify: `python3 -m unittest discover tests`.
5. **`/flow retro`.**
   - Files: `skills/flow-retro/SKILL.md`, `skills/flow/SKILL.md`, `tests/test_skills.py`.
   - Verify: `python3 -m unittest tests.test_skills`.
6. **Docs, descriptions and the version bump.**
   - Files: `README.md`, `docs/reference.md`, `docs/design.md`, `CLAUDE.md`, `skills/flow-wrap/SKILL.md` (front matter), `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`.
   - Verify: full verify, and `python3 scripts/check_version_bump.py main`.
7. **Scrub this task's record (AC9).**
   - Files: `docs/tasks/2026-12-13-session-feedback/*`.
   - Verify: a grep of the task folder for ticket ids, PR numbers and the two seed tasks' slugs returns nothing.

## Out of scope
- **The workflow changes the seed files suggest:** a playtest option at gate 2, conditional approval, an evidence budget, parallel tasks, a side-resource list, and a per-task outcome check. Those are what `/flow retro` exists to weigh.
- **Herdr panel or mod UI** for feedback or retro.
- **Syncing the inbox across machines.**

## Verification
- **Machine:**

  ```
  python3 -m unittest discover tests && node --test tests/herdr/*.test.mjs && claude plugin test . && python3 scripts/check_version_bump.py
  ```

  Plus `python3 scripts/check_version_bump.py main`.
- **Outcome:**
  1. Run `flow_feedback.py evidence` on a merged task in a private project whose task branch still exists locally. Check that it shows the backward move to implementation, two entries into `reporting`, and the Deviations. Then run it on a task whose branch is gone, and expect "history unavailable".
  2. Run `flow_feedback.py save` with the default inbox, with `FLOW_FEEDBACK_DIR` pointing into a repo (refused), and a second time for the same task (refused).
  3. Pipe a refused payload into the checkout's validator with a temporary `HOME`, and read the log line it writes.
  4. Walk `flow-retro` by hand over the two seed files in the real inbox. Expect at least "gate 2 has no playtest/conditional path" and "the record survives compaction" as recurring problems, with general descriptions that name no project detail.

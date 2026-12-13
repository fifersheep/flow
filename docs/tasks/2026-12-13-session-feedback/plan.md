# Plan: session feedback

## Intent
Every Flow task ends by leaving a short feedback file on how the workflow went, built from evidence in its record. The file goes to a private inbox outside every repo. A new `/flow retro` reads the inbox and turns problems that recur into general `/flow start …` task descriptions. Flow then improves from repeated evidence, not from one session's impression.

## Acceptance criteria
- [ ] **AC1** `skills/flow-wrap/SKILL.md` has a "Workflow feedback" step after "Learnings capture" and before "Close the record on the branch". It:
  - says the file is written outside every repo and never committed;
  - shows the whole draft in one question (save / edit / skip);
  - writes nothing when there is nothing to say.

  `tests/test_skills.py` asserts the step order and the never-committed wording.
- [ ] **AC2** `python3 hooks/flow_feedback.py evidence --root <checkout> --task <task dir>` prints, under headings:
  - the task's `[flow]`-tagged lines;
  - its Deviations;
  - its gate lines, with a count of gate-2 rounds;
  - every backward `phase:` move in `git log -p -- <task dir>/workflow.md`;
  - validator refusals logged for that checkout since the task's `created` date.

  Tested on a fixture repo that has each kind of evidence, plus one with none.
- [ ] **AC3** `python3 hooks/flow_feedback.py path --project <p> --slug <s>`:
  - prints `$HOME/.local/share/flow/feedback/<today>-<p>-<s>.md`;
  - honours `FLOW_FEEDBACK_DIR`;
  - exits 2 with a message if the folder is inside a git work tree.

  Tested.
- [ ] **AC4** Every validator refusal appends one JSON line (`ts`, `root`, `branch`, `tool`, `reason`) to `$HOME/.cache/flow/refusals.jsonl`. If that file can't be written, the refusal still exits 2 with the same message. When the file passes 1 MB it rolls over to `refusals.jsonl.1`. Tested in `tests/test_flow_validate.py`.
- [ ] **AC5** `/flow retro` is routed by `skills/flow/SKILL.md` to a new `skills/flow-retro/SKILL.md`. That skill:
  - reads the inbox through `flow_feedback.py list`;
  - groups items into problems, where "recurs" means reported by two or more tasks;
  - skips problems an earlier retro already turned into tasks, unless newer evidence says the fix didn't hold;
  - lets the user pick;
  - prints a `/flow start …` description for each pick, free of project names, ticket ids, people and project file paths;
  - records the retro in `<inbox>/retros/<date>.md`;
  - writes nothing to any repo.

  `tests/test_skills.py` asserts the route and the scrub wording.
- [ ] **AC6** `[flow]` tagging is asked for where friction is recorded: the comments in `templates/workflow.md` and the Deviations paragraph in `flow-implement`.
- [ ] **AC7** The feedback file has a template (`templates/feedback.md`). The README command table, `docs/reference.md` and `docs/design.md` cover:
  - the inbox location and override;
  - the privacy rule;
  - `/flow retro`;
  - why this adds no phase.
- [ ] **AC8** The version is 0.17.0 in all three fields, and `.flow.md` verify passes.

## Approach
- **One helper script does the mechanical parts, and the skills hold the judgement.** `hooks/flow_feedback.py` has three subcommands:
  - `evidence` gathers the record's facts;
  - `path` resolves the inbox and refuses a folder inside a repo;
  - `list` prints each inbox file's front matter, file name and items for the retro.

  This keeps `flow-wrap` and `flow-retro` short, and makes the gathering testable. The pattern follows `flow_platforms.py`, which the skills call as `<base dir>/../../hooks/…`.
- **The validator logs inside `block()`**, its single chokepoint. `main()` stores the payload's root, branch and tool in a module-level context first. Writing the log is wrapped in `try/except Exception: pass`, so the validator never fails closed.
- **The feedback step runs before the record closes**, so branch SHAs in its evidence still exist. The file lives outside the repo, so it doesn't touch the rule that the record closes with the merge. It applies to lite mode too, since `flow-wrap` serves both modes.
- **Retro keeps every inbox file.** A problem reported in January and again in March counts as recurring. A retro record notes which problems became tasks, so they aren't proposed twice.
- *Alternatives:*
  - A separate post-merge stage would write after the record closes (rejected in research).
  - An inbox in the flow repo would leak project details, since the repo is public (rejected by Scott).
  - Retro editing skills directly would skip gate 1 (rejected by Scott).

## Assumptions & open questions
- [answered 2026-12-13] The inbox is `~/.local/share/flow/feedback/`, outside every repo (Scott).
- [answered 2026-12-13] Retro outputs general `/flow start` descriptions for the problems the user picks (Scott).
- [answered 2026-12-13] Agents tag workflow friction with `[flow]` as it happens (Scott).
- [answered 2026-12-13] The feedback step is part of wind-down, not a new phase. Scott accepted the proposal.
- [assumed] One question approves the whole draft, not one item at a time. Both seed files and the design doc's "Ceremony creeps back" rule (`docs/design.md`) point that way.
- [assumed] The override is the env var `FLOW_FEEDBACK_DIR`, not `userConfig`. Skills can't read `userConfig`; only the mod reads it (`hooks/mod/register.tsx:193`).
- [assumed] The refusal log goes in `~/.cache/flow/`, next to `herdr-board.json` (`hooks/flow_herdr.py:249`). It is loss-tolerant, with a 1 MB rollover.
- [assumed] "Recurs" means reported by two or more distinct tasks. Two tasks in the same project still count, since the seed pair was exactly that.
- [assumed] The project name in a feedback file name is the checkout's top-level folder name. The file stays in the private inbox, so the name doesn't leak.
- [open — Scott, after the first few real retros] Whether the threshold of two is right, and whether singleton items should expire.

## Tasks
1. **Refusal log in the validator.**
   - Files: `hooks/flow_validate.py`, `tests/test_flow_validate.py`.
   - Verify: `python3 -m unittest tests.test_flow_validate`.
2. **The `flow_feedback.py` helper** (`evidence`, `path`, `list`).
   - Files: `hooks/flow_feedback.py`, `tests/test_flow_feedback.py`.
   - Verify: `python3 -m unittest tests.test_flow_feedback`.
3. **The feedback template and the wind-down step.**
   - Files: `templates/feedback.md`, `skills/flow-wrap/SKILL.md`, `tests/test_skills.py`.
   - Verify: `python3 -m unittest tests.test_skills`.
4. **`[flow]` tagging.**
   - Files: `templates/workflow.md`, `skills/flow-implement/SKILL.md`.
   - Verify: by reading the diff.
5. **`/flow retro`.**
   - Files: `skills/flow-retro/SKILL.md`, `skills/flow/SKILL.md`, `tests/test_skills.py`.
   - Verify: `python3 -m unittest tests.test_skills`.
6. **Docs and the version bump.**
   - Files: `README.md`, `docs/reference.md`, `docs/design.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, and `plugin.json`'s `description`, to mention retro.
   - Verify: the full `.flow.md` verify command, and `python3 scripts/check_version_bump.py main`.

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
  1. Run `flow_feedback.py evidence` on a merged task in a private project. Check that it surfaces its gate-2 rounds, its backward move to implementation, and its Deviations.
  2. Run `flow_feedback.py path` from inside a repo, both with and without `FLOW_FEEDBACK_DIR` pointing into one.
  3. Pipe a refused payload into the checkout's validator with a temporary `HOME`, and read the log line it writes.
  4. Walk `flow-retro` by hand over the two seed files in the real inbox. Expect at least "gate 2 has no playtest/conditional path" and "the record survives compaction" as recurring problems, with general descriptions that name no Beetopia detail.

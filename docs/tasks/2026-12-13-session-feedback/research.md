# Research: session feedback

## Findings
- **Wind-down already has a learnings step** (`skills/flow-wrap/SKILL.md:27-32`). It handles project lessons: each one is proposed one at a time and lands in CLAUDE.md, a skill or memory. Nothing in it covers lessons about Flow itself.
- **The record closes with the merge.** `flow-wrap` steps 2–3 (`:33-52`) commit everything to the branch before the merge and forbid writes to the record afterwards. So the feedback step has to run before step 2. A file *outside* the project repo can be written at any point without breaking that rule.
- **The validator has one refusal chokepoint.** `block()` (`hooks/flow_validate.py:47-49`) prints the reason and returns 2. It is the natural place to log refusals, as both seed files ask.
  - Constraint: the validator must never fail closed (`:4-5`, "any internal error → allow"). A logging failure must be swallowed.
- **Flow already keeps per-user state in `~/.cache/flow/`**: `herdr-board.json` (`hooks/flow_herdr.py:249`) and the iTerm venv (`hooks/flow_open.py:16`). Cache is fine for a refusal log, which can be rebuilt and may be lost. It is the wrong home for an inbox the user means to keep.
- **The lockdown never blocks writes outside the checkout** (`flow_validate.py:150-151`), and wind-down isn't a locked phase (`:18`). Writing the feedback file is never refused.
- **A user-facing command that isn't a phase already exists:** `/flow shape` is routed by `skills/flow/SKILL.md:28` to its own skill, with no workflow.md and no branch. `/flow retro` would follow the same pattern: a `flow-retro` skill, a router line, and README and reference rows.
- **Users pick settings through the plugin's `userConfig`** (`.claude-plugin/plugin.json:11-46`), read by the mod (`hooks/mod/register.tsx:193`). Skills don't read it, so a skill can't see an inbox-path setting that way.
- **Ceremony rule** (`docs/design.md`, Known limits, "Ceremony creeps back"): a change that adds a phase, gate or review loop has to say why it's worth it. This adds one step to wind-down and no phase, and it can produce nothing.
- **Version bumps:** this adds a skill and changes what wind-down asks of the user, so it is a **minor** bump, 0.16.0 → 0.17.0 (CLAUDE.md, "Version bumps").

## Constraints & prior art
- **The `fifersheep/flow` repo is PUBLIC** (`gh repo view`: `PUBLIC`).
  - Both seed files describe a private repo (bee-topia): ticket ids, PR numbers, design decisions, internal file names.
  - So an inbox inside the flow checkout must never be committed.
  - Anything `/flow retro` turns into a Flow change (PR text, skill wording) must be written in general terms, with no project specifics.
  - The two seed files currently sit untracked in `~/dev/flow/feedback/` in the main checkout. One `git add -A` would publish them.
- **The two seed files agree on these points** (the first "recurring" signal, n=2):
  - gate 2 has no path for a playtest or a conditional approval;
  - the record survives context compaction (worked);
  - the plan critic finds real blockers (worked);
  - harnesses and side resources live outside the record.
- **Ideas the seeds propose for this mechanism:**
  - pre-fill the file from the record (Deviations, gate lines, backward `phase:` moves in `git log -p -- workflow.md`) and from the refusal log;
  - a `[flow]` tag on decision-log and Deviations lines, so friction is captured at the moment it happens, not recalled;
  - write the file before the merge, while branch SHAs still exist.
- **The other seed suggestions are out of scope here:** playtest gate, conditional approval, evidence budget, parallel tasks, a side-resource list, a per-task outcome check. They are what `/flow retro` exists to weigh. Building them now would be the one-session overfitting this design avoids.

## Open questions
1. **Where does the inbox live, given the public repo?** (shape-changing → ask)
2. **What does `/flow retro` produce?** Direct skill edits, `/flow start` task descriptions, or tracker tickets. And how are processed entries marked so they aren't counted twice? (shape-changing → ask)
3. **The `[flow]` tag:** capture during the task, or only at wind-down? (shape-changing, small → ask)
4. **The seed files' current spot** in the public repo's checkout: move them now? (ask, with the inbox question)
- *Recorded, not asked:*
  - the user approves the feedback list with one question, not item by item (both seeds and the design doc's ceremony rule point that way);
  - the refusal log is JSONL in `~/.cache/flow/refusals.jsonl`, and logging failures are swallowed;
  - "nothing worth saying" means no file is written;
  - feedback can be skipped per task.

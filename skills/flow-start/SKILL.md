---
name: flow-start
description: Flow phase 1 (setup). Normally invoked via /flow with a new task description. Creates branch/worktree, task folder, workflow.md; recommends full or lite mode.
---

# Flow — setup

Argument: a task description, optionally with a ticket ref (e.g. "BEE-93: …").

1. **Read config.** `.flow.md` at repo root: `verify`, `verify-app`,
   `setup` (dependency-install command for fresh checkouts), `artifacts-dir`
   (default `docs/tasks`), `worktrees`, `## platforms` (a monorepo's
   per-platform paths and commands), `domain-agents`, `tracker`,
   `## tracker-status` (see the plugin's `templates/tracker-sync.md`) and
   `## on` (per-phase commands — read only by the `flow_events.py` hook; no
   skill ever runs them, so never fire one by hand).
   Missing file → defaults; ask for the verify command once and offer to
   save a `.flow.md`. No `## platforms` but the repo plainly holds several
   (e.g. `android/`, `ios/`, `web/`)? Mention the section once
   (`templates/flow-config-example.md` has one); write nothing unasked.
2. **Check the ticket.** Parse the leading identifier out of the argument
   ("BEE-93: …" → `BEE-93`); no identifier → skip this step, `ticket-id`
   stays blank. With a tracker configured, read the ticket and report its
   title + current status on one line (its labels too — step 4 reads them).
   **A ticket already in a completed or canceled status stops setup** — say
   so and confirm with the user before going further; it usually means the
   work is already done and this is a re-run.
3. **Recommend a mode.** lite = small, well-understood, few files, no design
   questions; full = everything else. Recommend one with a one-line reason;
   the user confirms (AskUserQuestion, options full/lite). If the user
   already stated a mode ("a lite ticket", "run this full"), don't re-ask —
   announce the mode with your reason and move on.
4. **Settle platforms** (only when platforms are configured: the resolver
   of step 6, run as `commands verify --root <repo root>`, prints a `scope:`
   line other than `none (no platforms configured)` — a `## platforms`
   heading whose entries are all commented out doesn't count. Else
   `platforms` stays blank and skip this). Infer which configured platforms
   the task is for from the ticket's labels, its title or Platforms line, or
   the description ("android: fix login crash"); several or `all` are fine.
   Announce it with its source — `platforms: android, web (from labels)` —
   and move on. Ask only when nothing says (AskUserQuestion, multiSelect over
   the configured platforms, your best guess marked recommended). Never
   leave it blank to dodge the question: blank means every platform.
5. **Create isolation.** Branch `flow/<slug>` from the default branch
   (worktree at the `.flow.md` `worktrees` path if configured; plain branch
   otherwise). Slug: kebab-case, ≤5 words, from the task description.
6. **Baseline checks.** Working tree clean. Ask the resolver what to run —
   `<this skill's base directory>/../../hooks/flow_platforms.py`, run with
   `python3`:

       python3 <resolver> commands setup  --root <checkout> --platforms <step 4>
       python3 <resolver> commands verify --root <checkout> --platforms <step 4>

   (`<checkout>` is the new worktree, or the repo root on a plain branch;
   omit `--platforms` when step 4 was skipped.) Run every `run` line from the
   checkout, in order — setup's first, since a fresh worktree has no
   installed dependencies. Record in workflow.md `Next action`: the `scope:`
   line, pass/fail per `run` line, and any `missing verify:` platforms (a red
   baseline is not fatal but MUST be recorded, so later failures are
   attributable). A `none:` line from `commands setup` just means nothing to
   install. From `commands verify` it means no usable verify command (no
   `.flow.md`, or `verify: {{…}}` copied unfilled): ask the user for one
   once (as step 1 does), run it, and offer to save it to `.flow.md` — a
   baseline that ran nothing is never recorded as green. Exit 2 means `.flow.md` is malformed or a platform
   name is wrong: show the message and fix it with the user. Later phases
   run verify per the plugin's `templates/platforms.md`.
7. **Create the task folder** `<artifacts-dir>/YYYY-MM-DD-<slug>/` and write
   `workflow.md` from the plugin's `templates/workflow.md`, filling every
   `{{placeholder}}`. `phase: setup`, `mode` as confirmed, `ticket` free text,
   `ticket-id` the bare identifier from step 2 (blank if none), `platforms`
   as settled in step 4 (comma-separated; blank if skipped). Then move the
   ticket to the `start` status per `templates/tracker-sync.md` and record
   `tracker-synced`.
8. **Advance.** Set `updated`, set `phase: research` (full) or
   `phase: planning` (lite), write `Next action`, then
   commit the task folder (`git add <task dir> && git commit -m "<slug>: setup" -- <task dir>`; nothing to commit is fine).
   This is the branch's first commit, so the record is tracked from the
   start and every later phase commits on top of it. Announce the
   transition, then invoke the `flow-research` or `flow-plan` skill.

Rules: never start on the default branch; never set `force:`; if a workflow.md
write is blocked by the validator, fix the transition — never work around it.
A failed tracker move is recorded and announced, never fatal — full rules in
`templates/tracker-sync.md`.

---
name: flow-review
description: Flow phase 6 (code review). Normally invoked via /flow. Dispatches the flow-reviewer against the diff and plan, fixes blocking findings inline, runs outcome verification.
---

# Flow — code review

1. **Dispatch `flow-reviewer`** (once) with: diff range
   (`<default-branch>...HEAD`), plan.md path, repo root, and the verify
   commands — the `scope:` and `run` lines `templates/platforms.md`'s
   resolver prints, pasted (the reviewer has no skill directory to find the
   script from). Do not review your own work inline instead — the fresh
   context IS the point.
2. **Write `review.md`** in the task folder from the reviewer's findings:
   Blocking / Advisory / Acceptance-criteria table / Checked. Note next to
   each finding what was done about it.
3. **Fix Blocking findings inline** (main session, visible), one commit per
   fix. Advisory: fix cheap ones; record the rest as report follow-ups.
   NOT-MET acceptance criteria are Blocking by definition.
4. **Re-verify:** verify per the plugin's `templates/platforms.md` (with
   `--base`, so review fixes that stray into another platform widen it too)
   must pass. Then **outcome verification**: `commands verify-app` the same
   way and run its `run` lines; for every platform on a `missing verify-app:`
   line, or on `none:`, drive the changed behavior by hand (run the app,
   exercise the feature) — green units alone don't count. Capture real output/screenshots for the report — and LOOK
   at them: open every produced artifact (screenshot, page, file) and
   confirm it shows what it claims. An exit code is not evidence; a
   screenshot harness can exit 0 while capturing blank frames.
5. **Advance.** Full mode: set `phase: reporting`. Lite mode: stay in
   `code-review` (the `flow-wrap` skill owns gate 2). Update `updated` +
   `Next action`, commit the task folder (`git add <task dir> && git commit -m "<slug>: review" -- <task dir>`; nothing to commit is fine) — review.md goes in with it — announce,
   then invoke `flow-report` (full) or `flow-wrap` (lite).

One reviewer pass. If fixes were extensive (>~30% of the diff changed),
tell the user and offer a second pass — never loop silently.

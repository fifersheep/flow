---
task: commit-record-guard-merge
title: Commit the task record from the start, and refuse a merge whose record isn't complete
ticket:
ticket-id:
tracker-synced:
mode: full
platforms:
phase: code-review
branch: flow/commit-record-guard-merge
worktree: .worktrees/flow/commit-record-guard-merge
created: 2026-12-07
updated: 2026-12-07
---

## Next action
Code review: dispatch flow-reviewer on main...HEAD against plan.md, write review.md, then outcome verification (pipe gh pr create / gh pr merge payloads into this worktree's hook). Verify after implementation: scope: none (no platforms configured) — pass (280 unittest, node ok, plugin test ok, 0.16.0 consistent and ahead of main).

Baseline (2026-12-07, from 6dbf0c2): scope: none (no platforms configured). Setup: none configured. Verify `python3 -m unittest discover tests && node --test tests/herdr/*.test.mjs && claude plugin test . && python3 scripts/check_version_bump.py`: pass (259 unittest, 38 node, plugin test ok, version 0.15.0 consistent).

## Decision log
<!-- gate entries look like: "- 2026-07-05 gate 1: plan approved by user"
     answered unknowns look like: "- 2026-07-05 Q: per-user or per-team limits? A: per-user"
     log an answer the moment it is given — conversation context does not
     survive a compaction; this file does -->
- 2026-12-07 Q: standalone Mac app instead of the Herdr tabs? A: no — stay in Herdr; this task is the first of three (record + merge guard, fresh cards, single-tab cockpit spike)
- 2026-12-07 Q: commit the task folder as the branch's first commit? A: yes
- 2026-12-07 Q: CI check for merges made in GitHub's web UI? A: no — the user merges from the CLI, preferably always
- 2026-12-07 Q: guard lite mode's local `git merge` too? A: yes
- 2026-12-07 mode: full (confirmed by user) — changes what the validator blocks; shell reading and wind-down ordering need research
- 2026-12-07 Q: merge guard reads @{u} or the PR head? A: the PR head, via `gh pr view --json headRefName,headRefOid`; fails open if gh fails
- 2026-12-07 Q: commit the task folder only at setup + implement, or at every phase change? A: every phase change; implementation ticks Progress before each code commit
- 2026-12-07 plan critic: no blocking findings; 13 advisories taken (push before PR create, deferred-merge path, no post-merge record write, GH_REPO, lost cwd, force copies, test harness env, skill-text test, docs)
- 2026-12-07 gate 1: plan approved by user

## Progress
- [x] 1. Shell reader — `pr_actions` in hooks/flow_shell.py
- [x] 2. Record checks + validator wiring — hooks/flow_record.py
- [x] 3. Skills commit at each phase change
- [x] 4. Docs + bump

## Deviations
<!-- record at the moment they happen, never reconstructed later -->
- 2026-12-07 local `git merge` guard narrowed (review advisory 1): it now applies only when the receiving branch isn't one a task claims, so catching up with a task branch's own remote or stacking isn't refused. The receiving branch is the one a `git checkout`/`git switch` earlier in the same command moved to (else the one checked out), so `git checkout main && git merge flow/x` is still held. `pr_actions` tuples gained a 4th field (`into`).

---
task: commit-record-guard-merge
title: Commit the task record from the start, and refuse a merge whose record isn't complete
ticket:
ticket-id:
tracker-synced:
mode: full
platforms:
phase: research
branch: flow/commit-record-guard-merge
worktree: .worktrees/flow/commit-record-guard-merge
created: 2026-12-07
updated: 2026-12-07
---

## Next action
Research: how flow_shell reads commands (to spot `gh pr create`, `gh pr merge`, a local `git merge`), where the skills commit, and how wind-down orders commit → push → merge so the guard can see `phase: complete` at `@{u}`. Write research.md.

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

## Progress
<!-- replace this comment with one checkbox per plan task; keep this heading (never add a second ## Progress) -->

## Deviations
<!-- record at the moment they happen, never reconstructed later -->

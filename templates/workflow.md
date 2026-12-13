---
task: {{slug}}
title: {{one-line title}}
ticket: {{ticket-or-blank}}
ticket-id: {{bare-identifier-or-blank}}
tracker-synced: {{blank-until-a-status-is-written}}
mode: {{full-or-lite}}
platforms: {{comma-separated-platforms-or-blank — only when .flow.md has ## platforms}}
phase: setup
branch: {{branch}}
worktree: {{worktree-path-or-blank}}
created: {{YYYY-MM-DD}}
updated: {{YYYY-MM-DD}}
---

## Next action
Run environment checks, then advance to the first working phase.

## Decision log
<!-- gate entries look like: "- 2026-07-05 gate 1: plan approved by user"
     answered unknowns look like: "- 2026-07-05 Q: per-user or per-team limits? A: per-user"
     log an answer the moment it is given — conversation context does not
     survive a compaction; this file does
     friction with FLOW itself (a step that didn't fit, a check skipped, a
     validator refusal you had to work through) gets a [flow] tag AFTER the
     date, so gate lines still parse: "- 2026-07-05 [flow] verify-app checks
     the wrong surface for this task". Wind-down's feedback starts from these -->

## Progress
<!-- replace this comment with one checkbox per plan task; keep this heading (never add a second ## Progress) -->

## Deviations
<!-- record at the moment they happen, never reconstructed later; a deviation
     caused by FLOW rather than the task gets [flow] after the date -->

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
     survive a compaction; this file does -->

## Progress
<!-- replace this comment with one checkbox per plan task; keep this heading (never add a second ## Progress) -->

## Deviations
<!-- record at the moment they happen, never reconstructed later -->

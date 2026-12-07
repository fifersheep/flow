# Plan — Commit the task record from the start, and refuse a merge whose record isn't complete

## Intent
A task's folder rides in its own PR every time: skills commit it at each phase change, and the validator refuses to open a PR with the folder uncommitted, or to merge one whose committed record isn't `phase: complete` with gate 2 recorded. That ends the follow-up "mark complete" PRs and the merged-without-record tasks.

## Acceptance criteria
- [ ] `gh pr create` from a checkout whose task folder (task `branch:` = the PR's head branch) has an untracked or modified file is refused (exit 2), and the message names the folder. Clean folder → allowed. — test
- [ ] `gh pr merge [n|url|branch]` is refused when workflow.md at the PR's `headRefOid` (from `gh pr view`) is not `phase: complete`, or lacks a dated `gate 2:` line; allowed when it has both. — test with a fake `gh` on PATH
- [ ] `gh pr merge` is refused when a local worktree has a task on the PR's head branch but the commit at the head has no record for it ("task folder isn't in the PR"). — test
- [ ] `git merge <ref>` (lite / local merge) is held to the same record check at `<ref>`. — test
- [ ] Allowed (exit 0): a PR or ref with no flow task anywhere; `gh` missing or failing; `-R/--repo`; `--disable-auto`; `git merge --abort`; `force: true` on the task. — tests
- [ ] The checks read commands the way the lockdown does: `cd X && gh pr merge`, `env … gh`, `bash -c '…'`, heredoc bodies ignored. — flow_shell tests
- [ ] Every phase skill commits the task folder when it advances; flow-implement ticks Progress before the code commit so both land together; flow-wrap pushes before it merges. — read the skill diffs
- [ ] README "What the gates do and don't cover" and `docs/reference.md` "The validator" describe the new refusals and their limits (web-UI merges, `git push x:main`, a push between check and merge).
- [ ] Version 0.15.0 → 0.16.0 in all three fields; full verify green.

## Approach
Two layers. **Skills** keep the record inline: one sentence in each phase skill's advance step — `git add <task dir> && git commit -m "<task>: <phase>" -- <task dir>` (pathspec, so staged code isn't swept in; "nothing to commit" is fine). **The validator** enforces at the two points that matter, PR creation and merge:

- `flow_shell.py` gains `pr_actions(command, cwd)`, built on the same tokenizer and cwd tracking as `writes` (factored into one `simple(command, cwd)` iterator both use). It returns `("create", head, cwd)`, `("merge", selector, cwd)` and `("git-merge", ref, cwd)`; `-R/--repo`, `--disable-auto`, `--abort/--continue/--quit` yield nothing.
- New `hooks/flow_record.py` holds the checks, so `flow_validate.py` stays small: find the task on a branch across the repo's worktrees (`flow_status.worktrees`), check a task folder is clean (`git status --porcelain -- <dir>`), and read the record at a commit (`git ls-tree` + `git show <oid>:<path>`, matched on `branch:`). `gh pr view [sel] --json headRefName,headRefOid` resolves a PR; any gh/git failure → allow. A head commit not present locally, on a branch a local task claims → refuse with "fetch or push, then merge".
- `flow_validate.check_shell` calls it after the write lockdown.

Alternatives: `@{u}` instead of the PR head (rejected by user: can be stale or another branch); a CI check (rejected: user merges from the CLI); auto-committing from the PostToolUse hook (rejected: a hook committing behind the model's back mixes staged work and surprises).

## Assumptions & open questions
- [answered 2026-12-07] Merge check reads the PR head via `gh pr view`, fails open if gh fails — decision log.
- [answered 2026-12-07] Skills commit the task folder at every phase change — decision log.
- [answered 2026-12-07] Lite mode's local `git merge` is guarded; no CI check — decision log.
- [assumed] Progress ticks drop the commit sha: the tick now lands in the same commit, so its own sha can't be known; the commit subject (`<type>: <plan task title>`) finds it. Nothing reads the sha (`grep -rn sha` over skills/templates/hooks/herdr: only flow-implement:18 writes it).
- [assumed] A PR/ref whose branch no task claims (no record at the head, none in any local worktree) is not a flow branch → allowed. The worktree-removed case still works: the record at the head is found by `branch:`.
- [assumed] Matching a `git merge` ref to a task: the record's `branch:` equals the ref, or the ref ends in `/<branch>` (`origin/flow/x`).
- [assumed] `gh pr create` check finds the task by head branch (`-H` or the current branch) across worktrees; it doesn't require a push — gh pushes itself.
- [open — user, later] A push between the check and the merge isn't seen; `--match-head-commit <oid>` could pin it. Not now.

## Tasks
1. Shell reader — files: `hooks/flow_shell.py`, `tests/test_flow_shell.py` — factor `simple()`, add `pr_actions()`; verify: `python3 -m unittest tests.test_flow_shell -v`.
2. Record checks + validator wiring — files: `hooks/flow_record.py` (new), `hooks/flow_validate.py`, `tests/test_flow_validate.py` (new `TestRecordGuard`, fake `gh` via PATH) — verify: `python3 -m unittest tests.test_flow_validate -v`.
3. Skills commit at each phase change — files: `skills/flow-start`, `flow-research`, `flow-plan`, `flow-implement` (tick before commit, no sha), `flow-review`, `flow-report` (commit + push before `gh pr create`, push on gate-2 iterations), `flow-wrap` (commit, push, then merge; lite entry likewise) `SKILL.md` — verify: read the diff; `claude plugin validate .`.
4. Docs + bump — files: `README.md`, `docs/reference.md`, `docs/design.md` (Known limits line), `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` — verify: `python3 scripts/check_version_bump.py main`.

## Out of scope
- Merges in GitHub's web UI, `git push origin x:main`, merge queues.
- Fresh cards in the Herdr panel and the single-tab cockpit (tasks 2 and 3 of the roadmap).
- Committing the in-flight bee-topia task's folder (one manual commit when its PR is due).

## Verification
- Machine: `python3 -m unittest discover tests && node --test tests/herdr/*.test.mjs && claude plugin test . && python3 scripts/check_version_bump.py`, plus `claude plugin validate .` and `python3 scripts/check_version_bump.py main`.
- Outcome: pipe real payloads into the hook from this worktree: (a) `gh pr create` with a scratch file dropped in the task folder → refused, naming it; (b) once this PR is open and its record is at `reporting`, `gh pr merge <n>` → refused with the phase; (c) at wind-down, after committing `phase: complete` and pushing, the same payload → allowed. This task's own merge is the live end-to-end run.

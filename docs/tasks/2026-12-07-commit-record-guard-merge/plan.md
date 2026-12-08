# Plan — Commit the task record from the start, and refuse a merge whose record isn't complete

## Intent
A task's folder rides in its own PR every time: skills commit it at each phase change, and the validator refuses to open a PR with the folder uncommitted or unpushed, or to merge one whose committed record isn't `phase: complete` with gate 2 recorded. That ends the follow-up "mark complete" PRs and the merged-without-record tasks.

## Acceptance criteria
- [ ] `gh pr create` for a branch a task claims (`-H [owner:]branch`, or the current branch) is refused (exit 2) when the task folder has an untracked or modified file (message names the folder), or when the branch has no upstream or is ahead of it ("push first"). Clean and pushed → allowed. — test
- [ ] `gh pr merge [n|url|branch]` is refused when workflow.md at the PR's `headRefOid` (from `gh pr view`) is not `phase: complete`, or lacks a dated `gate 2:` line; allowed when it has both. — test with a fake `gh` on PATH
- [ ] `gh pr merge` is refused when a local worktree has a task on the PR's head branch but the head commit has no record for it ("task folder isn't in the PR"), or the head commit isn't in this clone ("fetch or push, then merge"). — test
- [ ] `git merge <ref>` (lite / local merge) is held to the same record check at `<ref>`. — test
- [ ] Allowed (exit 0): a PR or ref no task claims; `gh` missing or failing; `-R/--repo` or a `GH_REPO=` prefix; a cwd the reader lost (`cd -`, `cd $X`); `--disable-auto`; `git merge --abort/--continue/--quit`; `force: true` in the record at the head or in any local copy of the task. — tests
- [ ] The checks read commands the way the lockdown does: `cd X && gh pr merge`, `env … gh`, `bash -c '…'`, heredoc bodies ignored. — flow_shell tests
- [ ] Every phase skill's advance step commits the task folder with a pathspec commit; flow-implement ticks Progress before the code commit; flow-report and flow-wrap push before `gh pr create` / merging; the deferred-merge path sets `complete` right before the merge; nothing writes the record after the merge. — `tests/test_skills.py` greps the skill text for each
- [ ] README "What the gates do and don't cover" and `docs/reference.md` "The validator" describe the new refusals and their limits; CLAUDE.md's layout names `flow_record.py`.
- [ ] Version 0.15.0 → 0.16.0 in all three fields; full verify green.

## Approach
Two layers. **Skills** keep the record inline: one sentence in each phase skill's advance step — `git add <task dir> && git commit -m "<task>: <phase>" -- <task dir>` (pathspec, so staged code isn't swept in; "nothing to commit" is fine). **The validator** enforces at PR creation and merge:

- `flow_shell.py` gains `pr_actions(command, cwd)`, on the same tokenizer and cwd tracking as `writes` (factored into one `simple(command, cwd)` iterator both use, which keeps the leading assignments so `GH_REPO=` is visible). It returns `("create", head, cwd)`, `("merge", selector, cwd)` and `("git-merge", ref, cwd)`. `-R/--repo`, `GH_REPO=`, `--disable-auto`, `--abort/--continue/--quit` and a `None` cwd yield nothing. `-H owner:branch` becomes `branch`. Module docstring updated.
- New `hooks/flow_record.py` holds the checks, so `flow_validate.py` stays small:
  - `task_on(root, branch)`: the task claiming a branch, across the repo's worktrees (`flow_status.worktrees`).
  - `create_problem(...)`: `git status --porcelain -- <dir>` non-empty → uncommitted; no `@{u}` or `git rev-list --count @{u}..HEAD` > 0 → push first.
  - `record_at(root, oid, branch)`: one `git grep -l -e '^branch: <branch>$' <oid> -- '<adir>/*/workflow.md'`, then `git show` of the hit.
  - `merge_problem(...)`: `gh pr view [sel] --json headRefName,headRefOid` resolves a PR; `git cat-file -e <oid>` checks it's here. Any gh/git failure → allow.
- `flow_validate.check_shell` calls them after the write lockdown.

Alternatives: `@{u}` instead of the PR head (rejected by user: can be stale or another branch); a CI check (rejected: user merges from the CLI); auto-committing from the PostToolUse hook (rejected: a hook committing behind the model's back mixes staged work and surprises).

## Assumptions & open questions
- [answered 2026-12-07] Merge check reads the PR head via `gh pr view`, fails open if gh fails — decision log.
- [answered 2026-12-07] Skills commit the task folder at every phase change — decision log.
- [answered 2026-12-07] Lite mode's local `git merge` is guarded; no CI check — decision log.
- [assumed] Progress ticks drop the commit sha: the tick lands in the same commit, so its sha can't be known; the commit subject (`<type>: <plan task title>`) finds it. Nothing reads the sha (only `skills/flow-implement/SKILL.md:18` writes it; critic confirmed).
- [assumed] With a domain agent (`skills/flow-implement/SKILL.md:25-28`), the agent doesn't commit; the main session verifies, ticks and commits both.
- [assumed] A PR/ref no task claims (no record at the head, none in any local worktree) is not a flow branch → allowed. The worktree-removed case still works: the record at the head is found by `branch:`.
- [assumed] A `git merge` ref matches a task when the record's `branch:` equals the ref or the ref ends in `/<branch>` (`origin/flow/x`).
- [assumed] `gh pr create` can't push from Claude's non-TTY Bash (`--head` skips pushing, per gh's help), so the skill pushes first and the guard checks it.
- [assumed] After the merge, the tracker's `merged` move is announced, not written to `tracker-synced`: the record is closed at the merge, and a write after it is exactly the dirty-folder follow-up this removes. `templates/tracker-sync.md:27,37` updated to say so; the drift check reads the move's result.
- [assumed] `force: true` counts from the record at the head or any local copy — it's the user's escape hatch, so either place they put it works.
- [open — user, later] A push between the check and the merge isn't seen; `--match-head-commit <oid>` could pin it.

## Tasks
1. Shell reader — files: `hooks/flow_shell.py`, `tests/test_flow_shell.py` — factor `simple()`, add `pr_actions()`; verify: `python3 -m unittest tests.test_flow_shell -v`.
2. Record checks + validator wiring — files: `hooks/flow_record.py` (new), `hooks/flow_validate.py`, `tests/test_flow_validate.py` (`run_hook` gains an `env` argument; new `TestRecordGuard` with a fake `gh` dir first on PATH and a PATH with no `gh` for the missing case; commits pass `-c user.email/-c user.name`) — verify: `python3 -m unittest tests.test_flow_validate -v`.
3. Skills commit at each phase change — files: `skills/flow-start`, `flow-research`, `flow-plan`, `flow-implement` (tick before commit, no sha, delegation), `flow-review`, `flow-report` (commit + push before `gh pr create`, push on gate-2 iterations), `flow-wrap` (commit, push, then merge; lite entry; deferred merge; no post-merge record write) `SKILL.md`, `templates/tracker-sync.md`, `tests/test_skills.py` (new) — verify: `python3 -m unittest tests.test_skills -v`.
4. Docs + bump — files: `README.md`, `docs/reference.md`, `docs/design.md` (Known limits: web-UI merges, `git push x:main`, `git pull origin <branch>`, `## on` commands that merge, a push between check and merge), `CLAUDE.md` (layout), `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` — verify: `python3 scripts/check_version_bump.py main`.

## Out of scope
- Merges in GitHub's web UI, `git push origin x:main`, `git pull origin <branch>`, merge queues, `## on` commands that merge.
- Fresh cards in the Herdr panel and the single-tab cockpit (roadmap tasks 2 and 3).
- Committing the in-flight bee-topia task's folder (one manual commit when its PR is due).

## Verification
- Machine: `python3 -m unittest discover tests && node --test tests/herdr/*.test.mjs && claude plugin test . && python3 scripts/check_version_bump.py`, plus `claude plugin validate .` and `python3 scripts/check_version_bump.py main`.
- Outcome: pipe real payloads into this worktree's `hooks/flow_validate.py` with the real `gh`: (a) `gh pr create` with a scratch file in the task folder → refused, naming it; (b) once this PR is open and its record is at `reporting`, `gh pr merge <n>` → refused with the phase; (c) at wind-down, after committing `phase: complete` and pushing, the same payload → allowed. (This session runs the installed 0.15.0 hook, so the merge itself isn't the evidence; these piped runs are.)

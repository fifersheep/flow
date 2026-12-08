# Review — commit-record-guard-merge

One flow-reviewer pass over `main...HEAD` against plan.md.

## Blocking
None.

## Advisory
1. **A local merge into a task branch is refused** (`hooks/flow_record.py` `git_merge_problem`). The guard checked the ref being merged, never the branch receiving it: on `flow/x` at `implementation`, `git merge origin/flow/x` (catching up with its own remote) was refused, as would a stacked task merging another task's unfinished branch. — **Fixed:** the check applies only when the branch checked out is one no task claims (the default branch, in practice). Deviation recorded.
2. **"Ahead of its upstream" can mislead** (`flow_record.py` `create_problem`): a branch whose upstream is `origin/main` (autoSetupMerge) stays "ahead" after `git push origin flow/x`; only `git push -u origin <branch>` clears it. — **Fixed:** the message names `git push -u origin <branch>`.
3. **`TestPrActions` sits after `if __name__ == "__main__"`** in `tests/test_flow_shell.py`, so running the file directly skips it (discover and `-m unittest` run it). — **Fixed:** moved above.
4. **Untested allows**: `force: true` in the record at the head; `git merge --quit`. — **Fixed:** tests added.

## Acceptance criteria
| Criterion | Status | Evidence |
|---|---|---|
| `gh pr create` refused dirty/untracked/unpushed/ahead; allowed clean + pushed | MET | `test_create_refused_with_an_uncommitted_task_folder`, `test_create_refused_until_pushed`, `test_create_on_a_branch_no_task_claims`; outcome (a) on this repo |
| `gh pr merge` refused unless head record complete + gate 2 | MET | `test_merge_refused_until_the_record_is_complete`, `test_merge_checks_the_pushed_head_not_the_working_tree` |
| Refused: record never committed; head not in clone | MET | `test_merge_refused_when_the_folder_never_reached_the_pr`, `test_merge_refused_when_the_head_isnt_here` |
| `git merge <ref>` same check | MET | `test_local_merge_holds_the_ref_to_the_record` (+ the advisory-1 fix) |
| Allowed cases | MET after fix 4 | shell `test_not_guarded`; validator allow tests; force-at-head and `--quit` added |
| Read like the lockdown | MET | `test_read_like_the_lockdown`; `writes()` on shared `simple()`, no lockdown regression |
| Skills keep the record inline | MET | `tests/test_skills.py` |
| Docs | MET | README, reference "The task record at the PR", design Known limits, CLAUDE.md layout |
| 0.16.0, verify green | MET | `check_version_bump.py main` → 0.15.0 → 0.16.0; 280 tests OK |

## Outcome verification (this repo, real gh, this worktree's hook)
- `gh pr create` with a stray `scratch.txt` in the task folder → exit 2, "has uncommitted changes in docs/tasks/2026-12-07-commit-record-guard-merge … ?? …/scratch.txt".
- `gh pr create`, folder clean, branch unpushed → exit 2, "branch flow/commit-record-guard-merge isn't pushed — push it (git push -u origin …)".
- `git merge --no-ff flow/commit-record-guard-merge` from the main checkout → exit 2, "the task record at flow/commit-record-guard-merge says … phase 'code-review' — finish wind-down first".
- `git checkout main && git merge flow/commit-record-guard-merge` from the worktree → exit 2, same message (the switch in the command counts).
- `gh pr merge --squash` before a PR exists (gh fails) → exit 0 (fails open).
- `git merge origin/main` on the task branch → exit 0 (into a task branch: not held).
- Re-verify after fixes: unittest OK, node ok, plugin test ok, `check_version_bump.py main` → 0.15.0 → 0.16.0. `verify-app`: none configured, so the runs above are the outcome evidence.

## Checked
Full diff and scope (every file maps to plan tasks 1–4); `flow_record.py` in full; the `simple()` refactor's effect on `writes()`; gate-2 regex agrees with the state machine's; skill ordering (tick → commit, commit → push → `gh pr create`, complete → commit → push → merge; no write after the merge); scratch-repo probes piped into this worktree's hook.

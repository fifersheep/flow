# Report — Commit the task record from the start, and refuse a merge whose record isn't complete

## Changed vs plan
All four plan tasks done ([plan.md](plan.md)); each Progress tick rode in the commit with its code.

1. **Shell reader** (`hooks/flow_shell.py`). `writes()` and the new `pr_actions()` share one `simple()` iterator (tokenizer, heredocs, `cd` tracking, wrappers, `bash -c`). `pr_actions()` finds `gh pr create` (head from `-H [owner:]branch`), `gh pr merge [n|url|branch]` and `git merge <ref>`. It skips `-R`, `GH_REPO=`, `--disable-auto`, `--abort/--continue/--quit`, `--help`, and a lost cwd.
2. **Record checks** (`hooks/flow_record.py`, new; wired in `flow_validate.check_shell`):
   - `gh pr create` is refused while the task folder is dirty or untracked, or while the branch is unpushed or ahead of its upstream.
   - `gh pr merge` reads the record at the PR's `headRefOid` (from `gh pr view`). It's refused unless the record says `phase: complete` and has a dated `gate 2:` line. It's also refused when a local task claims the branch but the head commit has no record, or when the head commit isn't in the clone.
   - A local `git merge` gets the same check, at the ref being merged.
   - A failure of gh or git lets the command through.
3. **Skills.**
   - Every phase skill commits the task folder when it advances (a pathspec commit, so staged code isn't swept in).
   - flow-implement ticks Progress before the code commit, and the tick no longer records a sha. With a domain agent, the agent doesn't commit.
   - flow-report commits and pushes before `gh pr create`.
   - flow-wrap commits `complete` and pushes before merging. A deferred merge completes the record right before the merge.
   - The `merged` tracker move is announced, not written to the record (`templates/tracker-sync.md`).
   - `tests/test_skills.py` checks the skill wording.
4. **Docs and bump.** README, `docs/reference.md` ("The task record at the PR"), `docs/design.md` (known limit: merges Claude doesn't run), the CLAUDE.md layout. Version 0.15.0 → 0.16.0 (minor: it changes what the validator blocks).

## Deviations
- **The local `git merge` guard is narrower than planned.** The plan held every `git merge <ref>` to the record at `<ref>`. The reviewer reproduced a false refusal: on a task branch, `git merge origin/flow/x` (catching up with its own remote) was refused, and stacking one task on another would be too. The check now applies only when the receiving branch is one no task claims, which in practice means the default branch. Fixing that exposed a gap: `git checkout main && git merge flow/x` runs as a single command, and at hook time the checked-out branch is still the task branch. So `pr_actions()` now tracks a `git checkout`/`git switch` earlier in the same command and passes the receiving branch along, which made its tuples four fields wide.

## Evidence
Verify (`scope: none (no platforms configured)`), re-run for this report:

    python3 -m unittest discover tests   → Ran 284 tests in 30.159s  OK
    node --test tests/herdr/*.test.mjs    → tests 36, pass 36, fail 0
    claude plugin test .                  → 0 fail, Ran 38 tests across 1 file
    check_version_bump.py                 → ok: version 0.16.0 consistent across manifests
    check_version_bump.py main            → ok: 0.15.0 → 0.16.0

Outcome, using real payloads piped into this worktree's `hooks/flow_validate.py` against this repo and the real `gh` (full list in [review.md](review.md)):

    gh pr create   (stray file in task folder)      → exit 2  "has uncommitted changes in docs/tasks/2026-12-07-commit-record-guard-merge … ?? …/scratch.txt"
    gh pr create   (clean, unpushed)                → exit 2  "branch flow/commit-record-guard-merge isn't pushed — push it (git push -u origin …)"
    git merge --no-ff flow/commit-record-guard-merge (main checkout)
                                                    → exit 2  "the task record at flow/commit-record-guard-merge says … phase 'code-review' — finish wind-down first"
    git checkout main && git merge flow/…  (worktree) → exit 2  same
    gh pr merge --squash  (no PR yet; gh fails)     → exit 0  (fails open)
    git merge origin/main (on the task branch)      → exit 0  (into a task branch: not held)

Outcome (b), against this PR (#21) with its record at `reporting` (head 10299cd):

    gh pr merge 21 --squash --delete-branch         → exit 2  "the task record at the PR's head (flow/commit-record-guard-merge) says task 'commit-record-guard-merge' is in phase 'reporting' — finish wind-down first: set phase: complete, commit the task folder, push, then merge"

Outcome (c), the same payload once wind-down has committed and pushed `phase: complete`, runs at wind-down.

This session runs the installed 0.15.0 hook, so this PR's own merge is not itself evidence of the guard.

## Follow-ups
- `--match-head-commit <oid>` could pin the merge to the head the guard checked, which would close the push-between gap (left open in the plan, owner: user).
- In-flight tasks in other repos, such as bee-topia `zoom-to-fit-resize`, have an untracked task folder. Each needs one commit of that folder before its PR will open under 0.16.0.
- Roadmap tasks 2 (fresh Herdr cards) and 3 (the single-tab cockpit spike) are next.

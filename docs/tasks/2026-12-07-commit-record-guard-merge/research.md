# Research — commit the task record, guard the merge

## Findings

**Where the record falls out of the PR**
- No skill commits the task folder before wind-down. `skills/flow-start/SKILL.md` writes workflow.md (step 7) and advances (step 8) with no commit; research and plan write `research.md` / `plan.md` without committing them either.
- `skills/flow-implement/SKILL.md:17-18` commits the code (step 3) and *then* ticks Progress (step 4), so the tick is always one commit behind and is never committed by the skill.
- `skills/flow-wrap/SKILL.md` step 2 is the only commit of the task folder ("commit ALL wind-down repo changes"). An untracked folder makes it in only if that commit adds untracked files; `git commit -am` doesn't. Step 3 merges right after, with **no push** between commit and merge: a `gh pr merge` then merges a head without the completion commit.
- Live evidence: `bee-topia/.worktrees/flow/zoom-to-fit-resize` is at `implementation` with a code commit (`36565c9`) and its whole task folder untracked. History: roost #5, #7, #9 ("mark task complete") and bee-topia #106 ("Close out two stale flow tasks left at wind-down") are follow-up PRs.

**The validator today**
- `hooks/flow_validate.py:34-44` routes Bash to `check_shell` (`:168-184`), which only asks `flow_shell.writes` for written paths and applies the lockdown. Nothing looks at what a command *does* beyond writing files.
- Fail-open: any exception → exit 0 (`:187-193`). `force: true` in a task's frontmatter switches the task's checks off (`:69`, `:156`).
- `hooks/flow_shell.py` tokenizes properly (quotes, heredocs, `cd` tracking, wrappers like `env`/`sudo`, `bash -c` recursion): `tokenize` `:84`, `simple_commands` `:135`, `unwrap` `:155`, `git_writes` `:328` (handles `git -C DIR`). A new reader can reuse `strip_heredocs → tokenize → simple_commands → unwrap` and the cwd tracking in `writes` `:40-62`; it needs `(words, cwd)` per simple command, which `writes` computes but doesn't expose.
- Phases/gates: `hooks/flow_common.py` `CHAINS`, `GATES` (`"wind-down": "gate 2:"`), `parse_frontmatter`, `artifacts_dir`. The gate-line regex is in `flow_validate.py:83` and `flow_status.py:25` (`GATE_LINE_RE`).
- Finding every checkout's tasks: `flow_status.worktrees(root)` `:50` lists `(path, branch)` for all worktrees of a repo.

**The commands to guard** (gh 2.76.1, from `--help`)
- `gh pr merge [<number> | <url> | <branch>]`; with no argument, the current branch's PR. Value-taking flags: `-A/--author-email`, `-b/--body`, `-F/--body-file`, `-t/--subject`, `--match-head-commit`, inherited `-R/--repo`. `--auto`, `--admin` still merge → guard them too; `--disable-auto` doesn't merge.
- `gh pr create`: head is `-H/--head` or the current branch. Value flags: `-B -b -F -H -T -t --recover`, plus `-a -l -m -p -r -R` (assignee, label, milestone, project, reviewer, repo).
- `gh pr view [arg] --json headRefName,headRefOid` names the exact commit a merge would land. `gh pr merge` needs the network anyway, so asking gh costs nothing new; `@{u}` is only the last-fetched tracking ref and can be behind the PR or point at a different branch.
- Local merge (lite, no remote): `git merge [opts] <ref>…`; value flags `-m -F -s -X --into-name`, and `--abort/--continue/--quit` take no ref. The merged ref's committed record is `git show <ref>:<path>`, whatever branch is checked out.

**Tests**
- `tests/test_flow_validate.py`: subprocess harness `run_hook(payload, project_dir)` with a temp-repo `Repo` fixture and `bash(command, cwd)` payloads; `TestShellLockdown` `:238` is the pattern. A fake `gh` can go on `PATH` through the env `run_hook` passes.
- `tests/test_flow_shell.py`: pure-function cases on `writes`.

**Docs that describe what the validator blocks**: README "What the gates do and don't cover" (`README.md:161-175`), `docs/reference.md` "The validator" (`:21-65`).

## Constraints & prior art
- CLAUDE.md: minor bump (changes what the validator blocks); all three version fields.
- design.md: gates in a PreToolUse hook; "defend against drift, not forgery"; validator stays small and tested; a validator bug must never wedge work, so it fails open.
- No README image shows this (the `blocked` shot is a gate-1 edit refusal), so no retake.
- In-flight tasks after upgrade: an untracked task folder blocks `gh pr create` until committed — one commit, not a format break, so minor rather than major.

## Open questions
1. **What the merge guard reads** → answered 2026-12-07: the PR head via `gh pr view --json headRefName,headRefOid`; gh failing → allow.
2. **When skills commit the task folder** → answered 2026-12-07: at every phase change; implementation ticks Progress before each code commit.
3. Which task does a merge belong to? → code-resolvable: the task whose `branch:` is the PR's head branch, looked for in the committed tree at the head and in every local worktree. A record only in a working tree → "not committed" refusal. No record anywhere → not a flow branch → allow.
4. Fail-open cases (gh missing, no network, unreadable tree, `-R` naming another repo) → conventional default: allow, as the validator does on its own errors.
5. `git push origin flow/x:main` and merges from the GitHub web UI → out of scope; listed in the README's "don't cover".
6. The check reads the head at hook time; a push between the check and the merge isn't seen → note it; `--match-head-commit` could pin it later. Deferred, owner: user.

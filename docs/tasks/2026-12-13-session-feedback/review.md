# Review: session feedback

One pass by flow-reviewer over `main...HEAD`, against plan.md ACs 1–9.

## Blocking
None.

## Advisory (all fixed in the review-fix commit)
1. **The duplicate check over-matched, and `--replace` could delete another project's file.** `*-{project}-{task}.md` matched project `topia` against `bee-topia`'s file.
   - **Fixed:** a file now counts only on an exact `<date>-<project>-<task>.md` name.
   - Test: `test_a_project_whose_name_ends_another_projects_is_not_a_duplicate`.
2. **Refusal dates compared a UTC timestamp with a local `created` date.** A refusal on the creation morning east of UTC was dropped.
   - **Fixed:** `local_date()` converts the timestamp to the local date first.
   - Test: `test_a_refusal_counts_on_its_local_date` (TZ `Etc/GMT-10`).
3. **PR/merge refusals logged the session cwd's checkout, not the PR step's own.**
   - **Fixed:** `_CTX["at"]` is set per action from `pr_actions`' `at`.
   - One line, with no dedicated test: `pr_actions` already returns the checkout each step runs in, and the other attributions are tested.
4. **The privacy check failed open.** Any git error counted as "outside a repo", and `GIT_CEILING_DIRECTORIES` could hide a repo.
   - **Fixed:** every `GIT_*` variable is cleared for the check, and only git's plain "not a git repository" counts as outside. Anything else refuses.
   - Test: `test_git_ceiling_directories_cannot_hide_the_repo` (a nested folder under a ceiling).
5. **`git show <sha>:<rel>` resolved from the top-level, not the root.** A task under a nested `.flow.md` root showed no history.
   - **Fixed:** `<sha>:./<rel>`.
   - Test: `test_a_task_under_a_nested_flow_root_still_shows_its_history`.
6. **A second retro on the same day overwrote the first retro's record.**
   - **Fixed:** `flow-retro` adds `-2`, `-3`… and never overwrites a record.

Tests 1, 2, 4 and 5 were each run against the pre-fix `flow_feedback.py`: all four fail there and pass on the fix.

## Acceptance criteria
| AC | Status | Note |
|---|---|---|
| AC1 | MET | Step 1(a)/(b), with the ordering and wording asserted. The existing ordering tests still pass. |
| AC2 | MET | The over-match, UTC date and nested-root findings are fixed (advisories 2 and 5). |
| AC3 | MET | Duplicate rule and fail-closed check fixed (advisories 1 and 4). |
| AC4 | MET | Every `return 2` goes through `block()`. Logging can't change an outcome. |
| AC5 | MET | Same-day record fixed (advisory 6). |
| AC6 | MET | The tag goes after the date, and all three gate regexes still match. |
| AC7 | MET | Template, README, reference, design, CLAUDE.md and descriptions. |
| AC8 | MET | 0.17.0 in all three fields, ahead of main's 0.16.0. |
| AC9 | MET | `git log main..HEAD -p` holds no other project's ids, PR numbers or design details. Not yet pushed. |

## Checked (reviewer)
- Plan conformance: every file traces to a task, all 3 Deviations are recorded, no assertions were loosened.
- Every `block()` caller and `_CTX["at"]`.
- `transitions`, refusal matching and `save` under Python 3.9.6.
- The gate regexes in `flow_validate`, `flow_record` and `flow_status`.
- The docs against the code.
- The full verify, without touching the real refusal log.

## Verify after the fixes (scope: none, no platforms configured)
```
python3 -m unittest discover tests   → Ran 312 tests … OK
node --test tests/herdr/*.test.mjs   → pass 36, fail 0
claude plugin test .                 → 38 pass, 0 fail
check_version_bump.py                → ok: version 0.17.0 consistent across manifests
check_version_bump.py main           → ok: 0.16.0 → 0.17.0
~/.cache/flow                        → no refusals.jsonl (the suite left the real log alone)
```

## Outcome verification
1. **`evidence` on real tasks in a private project.**
   - On a merged task whose branch still exists, it printed `reporting → implementation (backward)` and `entries into reporting: 2`.
   - On a squash-merged task with no branch (read from a detached worktree of origin/main), it printed `history unavailable (squash-merged, or the branch is gone)`.
2. **`save` with a throwaway HOME.**
   - The first save wrote `<HOME>/.local/share/flow/feedback/2026-12-13-flow-outcome-check.md`, exit 0. The project name came out as `flow` from a worktree.
   - A second save for the same task: exit 2, "already exists".
   - `FLOW_FEEDBACK_DIR` inside the checkout: exit 2, "inside a git work tree", and no folder was created.
3. **The refusal log.** A refused Write piped into the checkout's validator with a throwaway HOME exited 2 and wrote one line: `ts`, `repo` = the fixture's `.git`, `branch: main`, `tool: Write`, and the lock reason.
4. **A hand walk of `flow-retro` over the two real inbox files** (2 tasks, 1 project, flow 0.16.0):
   - **Recurring problems:**
     - gate 2 offers only approve or request changes, while users answered with a third option (check it hands-on first / approve once a small agreed change is in);
     - harnesses and side resources live outside the task record.
   - **Recurring worked:** the plan critic's blocking finds; "Next action" across compaction; tracker sync.
   - **Singletons:** 11, waiting for a second report.
   - **The example description** for the first problem named no project, ticket, person or path, and carried the public-record warning.
   - Not saved as a retro record: that's for the first real `/flow retro`.

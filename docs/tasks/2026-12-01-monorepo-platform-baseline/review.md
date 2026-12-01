# Review — Platform-aware baseline and verify for monorepos

One flow-reviewer pass over `main...HEAD` (at b7faed4), against plan.md.

## Blocking
None. The reviewer found no path that makes the scope narrower than the diff for a well-formed config.

One criterion was PARTIAL, which counts as Blocking here:
- **"Nothing configured is loud" was PARTIAL** (`skills/flow-start/SKILL.md:57`). On a `none:` line, step 6 said "fall back to the verify command from step 1", but step 1 only asks for one when `.flow.md` is missing. A `.flow.md` with `verify: {{…}}` left unfilled gave the model nothing to fall back to. The same sentence also didn't say which kind it meant, though `none:` from `commands setup` is normal. **Fixed** (da773ef): on `none:` from verify, ask the user for a command once, run it, and offer to save it; `none:` from setup means nothing to install.

## Advisory
| # | Finding | Done |
|---|---|---|
| 1 | `flow_platforms.py:95`: a line containing `{{` was skipped, so a placeholder platform name made its keys attach to the platform above. Android could end up with `paths: ios/` and the iOS verify. A real `{{.Id}}` in a command was also dropped. | **Fixed** (ece3359). Only a line or value that is entirely `{{…}}` counts as a placeholder. A placeholder line in the section exits 2. Tests `test_placeholder_platform_name_fails_instead_of_merging` and `test_braces_inside_a_real_command_are_kept`. |
| 2 | `:123`: a key repeated under one platform overwrote the earlier one silently (two `verify:` lines; `paths:` split over two lines). | **Fixed** (ece3359). Exits 2 with `'<key>' given twice`. Test `test_duplicate_key_fails`. |
| 3 | `flow-start/SKILL.md:33`: step 4 checked for a `## platforms` heading, but the template copied as-is has that heading with every entry commented out. Setup would infer `web`, then step 6 would exit 2 `unknown platform`. | **Fixed** (da773ef). Step 4 runs only when the resolver's `scope:` isn't `none (no platforms configured)`. Checked: with the template copied as-is, `scope: none …` + `none:`. |
| 4 | `flow-start/SKILL.md:57`: the `none:` fallback. | **Fixed**. See Blocking. |
| 5 | `templates/platforms.md`: an added platform's verify ran with the other `run` lines before its setup, so a red result could be misread as a regression. | **Fixed** (da773ef). Widening steps 1–3 (setup, `platforms:`, Deviations) now come before the `run` lines, and the merge-base check after. |
| 6 | A silent deviation: the late-baseline meaning changed from the plan, and the `scope: all …` wording differs. | **Recorded** in workflow.md `## Deviations`. |
| 7 | `:56`: `## Platforms` (capitalised) was ignored. | **Fixed** (ece3359). The heading match ignores case. Test `test_heading_is_case_insensitive`. |
| 8 | Paths git C-quotes (`"`, `\`, tab) read as unmapped, which over-widened. | **Fixed** (ece3359). Uses `-z`. Test `test_paths_git_would_quote_still_map`. |
| 9 | A `./` prefix on `artifacts-dir` or `worktrees` wasn't excluded, which over-widened. | **Fixed** (ece3359). Test `test_dot_slash_config_dirs_are_excluded`. |
| 10 | `worktrees: <branch>` or `wt-<branch>` (worktrees in the repo root, no shared dir) isn't excluded, which over-widens. | **Follow-up.** Rare, and it only over-widens; `- ignore` or `.gitignore` covers it. |

## Acceptance criteria
| Criterion | Result | Evidence |
|---|---|---|
| No section gives today's behavior | MET | `test_no_section_is_todays_single_verify`; outcome case 1 |
| Nothing configured is loud | MET (after fix) | `test_no_flow_md_says_none`, `test_kind_not_configured_says_none`; outcome case 2 and template-as-is; flow-start step 6 asks |
| Declared scope, case-insensitive | MET | `test_top_level_then_declared_platform_only`, `test_names_are_case_insensitive_and_config_ordered`; case 3 |
| Unknown or malformed exits 2 | MET | `TestErrors`, now including placeholder and duplicate; case 9 |
| Diff widening (committed, uncommitted, untracked) | MET | `TestDiffWidening`; cases 4 and 6 |
| Renames count both sides | MET | `test_rename_out_of_a_platform_counts_both_sides`; case 5 |
| Unmapped → all; ignored → nothing; platform beats ignore | MET | tests; cases 6 and 7 |
| A bad base exits 2 | MET | `test_bad_base_fails_never_narrows`; case 8. No common ancestor also exits 2, now with a message. |
| Missing scope is visible | MET | `test_no_platforms_given_means_all_and_says_so`; case 10. The wording deviation is recorded. |
| Setup and verify-app resolve the same way | MET | tests; cases 3b and 11 |
| Shipped template parses clean | MET | `test_shipped_template_parses_clean_and_has_no_platforms` |
| Skills are wired | MET | grep: start names `flow_platforms.py`; implement, review, report and wrap name `templates/platforms.md`, which passes `--base` |
| Full suite green | MET | see Verification |

## Checked (reviewer)
- Conformance: the plan, the deviations, and all 21 files in the diff. No tests weakened. No UI files changed, so no screenshot retakes. The bump to 0.15.0 is minor and correct.
- The parser was probed: CRLF, tabs, `*` bullets, comments, placeholders, duplicates.
- `matches`: globs, `./`, case.
- Nine `worktrees:` shapes.
- Git: staged, unstaged, untracked; unicode, spaces and quotes in paths; run from a subdirectory; a linked worktree; a bad base; no common ancestor.
- flow-start's renumbering and the contract, read end to end.

## Verification (after fixes)

Machine (at da773ef):

    $ python3 hooks/flow_platforms.py commands verify --root . --base main
    scope: none (no platforms configured)
    run: python3 -m unittest discover tests && node --test tests/herdr/*.test.mjs && claude plugin test . && python3 scripts/check_version_bump.py
    Ran 259 tests … OK            (unittest; 41 of them test_flow_platforms)
    ℹ pass 36 / ℹ fail 0           (herdr)
    38 pass / 0 fail               (claude plugin test .)
    ok: 0.14.0 → 0.15.0            (check_version_bump.py main)
    ✔ Validation passed with warnings

The validate warnings come from files this branch doesn't touch: the `id` field in `marketplace.json`, the root `CLAUDE.md`, and the types in `tests/mod/flow.test.tsx`.

Outcome: a scratch monorepo (`android/`, `ios/`, `web/`, `shared/`, `docs/`; `echo` stand-in commands; branch `flow/web-login` off `main`):

    1  no section        → scope: none (no platforms configured) / run: make test
    2  no .flow.md       → scope: none (no platforms configured) / none: no verify command configured
    3  --platforms web   → scope: web (declared) / run: echo lint / run [web]: echo web-tests
    3b setup, web        → missing setup: web / none: no setup command configured
    4  android/ change   → scope: android, web (declared: web; widened by diff) / added: android (diff android/app/Main.kt)
    5  rename out of android/ → added: android (diff android/Foo.kt)
    6  untracked shared/ file → scope: android, ios, web … / added: android|ios (diff shared/new.ts, unmapped)
    7  docs/ change      → scope: web (declared)          (ignored)
    8  --base nosuch     → flow_platforms: git merge-base nosuch HEAD failed: … [exit 2]
    9  verfiy typo       → flow_platforms: platform 'ios': unknown key 'verfiy' … [exit 2]
    10 no --platforms    → scope: android, ios, web (all: no --platforms given)
    11 verify-app web,android → missing verify-app: android / run [web]: echo web-e2e
    12 running case 3's run lines printed: lint, web-tests
    template copied as-is → scope: none (no platforms configured) / none: no verify command configured

I also read flow-start end to end as if starting "web: fix login" in that repo:
- step 4 runs the resolver, sees platforms, and settles `web` from the description;
- step 6 runs setup (nothing to install), then verify (lint, then web-tests) and records the `scope:` line;
- step 7 writes `platforms: web`.

Every step says what to run.

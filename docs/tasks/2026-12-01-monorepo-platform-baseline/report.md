# Report — Platform-aware baseline and verify for monorepos

## Changed vs plan
All 5 plan tasks are done ([plan.md](plan.md); commits in workflow.md `## Progress`). Review fixes followed in two commits.

1. **`.flow.md` committed** (89b4653). This repo's own config, copied from `flow/bin-parked-task`.
2. **Resolver** (4e2eb60, review fixes ece3359): `hooks/flow_platforms.py commands <setup|verify|verify-app> [--root] [--platforms] [--base]`.
   - It parses `## platforms` and settles the scope: declared, or all with the reason given.
   - It widens the scope from the diff since the merge base: committed, uncommitted and untracked changes, and both sides of a rename. Unmapped paths add every platform; `ignore`, the artifacts dir and the worktrees dir add nothing.
   - It prints `scope:`, `added:`, `missing <kind>:`, `run …` or `none:` lines.
   - It exits 2 on a malformed config, an unknown platform or a git failure.
   - 41 tests in `tests/test_flow_platforms.py`.
3. **Templates** (10f1446):
   - the config example gets a commented `## platforms` example with `- ignore`;
   - `workflow.md` gets `platforms:`;
   - `ticket.md` gets an optional Platforms line;
   - `plan.md`'s Machine verification line refers to the resolver.
4. **Skills** (499d968, review fixes da773ef):
   - flow-start settles platforms (infer, announce, ask only if unclear) and runs the baseline through the resolver;
   - implement, review, report and wrap run verify per the new shared contract `templates/platforms.md`;
   - flow-shape fills a ticket's Platforms line when its scope is clear.
5. **Docs and version** (ea44c59): a Platforms section in `docs/reference.md`, a README Configuration bullet, and 0.14.0 → 0.15.0 (minor: setup asks something new; the config is additive).

A repo without `## platforms` is unchanged. The resolver prints its single `verify:` command, and in-flight tasks with no `platforms:` key read as "all".

## Deviations
- **`templates/platforms.md` added (task 4).**
  - What: a shared contract for calling the resolver, reading its lines, widening and the late baseline. Implement, review, report and wrap reference it instead of each repeating a 20-line recipe. Modelled on `templates/tracker-sync.md`.
  - Effect: the "skills are wired" criterion is satisfied by `flow_platforms.py` or `templates/platforms.md`.
- **What counts as an added platform's late baseline changed (caught in review, recorded late).**
  - Plan: the added platform's first verify was its late baseline.
  - Contract: its setup runs first. Only if its verify is then red does it re-run in a temporary worktree at the merge base, and that result is the baseline.
  - Why: a first run on the changed code can't tell a regression from a test that was already red; the merge-base run can.
- **Scope wording.** The plan wrote `scope: all (no --platforms given)`. The output is `scope: android, ios, web (all: no --platforms given)`, which names the platforms and is just as visible.

## Evidence
Verify at 08bf7f8. This repo has no `## platforms`, so the resolver gives today's single command:

    $ python3 hooks/flow_platforms.py commands verify --root . --base main
    scope: none (no platforms configured)
    run: python3 -m unittest discover tests && node --test tests/herdr/*.test.mjs && claude plugin test . && python3 scripts/check_version_bump.py

    $ python3 -m unittest discover tests
    Ran 259 tests in 22.858s
    OK
    $ python3 -m unittest tests.test_flow_platforms
    Ran 41 tests in 6.501s
    OK
    $ node --test tests/herdr/*.test.mjs
    ℹ tests 36
    ℹ pass 36
    ℹ fail 0
    $ claude plugin test .
     38 pass
     0 fail
    $ python3 scripts/check_version_bump.py && python3 scripts/check_version_bump.py main
    ok: version 0.15.0 consistent across manifests
    ok: 0.14.0 → 0.15.0
    $ claude plugin validate .
    ✔ Validation passed with warnings

The validate warnings come from files this branch doesn't touch: the `id` field in `marketplace.json`, the root `CLAUDE.md`, and the types in `tests/mod/flow.test.tsx`.

Outcome, against a scratch monorepo (`android/`, `ios/`, `web/`, `shared/`, `docs/`, `echo` stand-ins, branch `flow/web-login`). Full output is in [review.md](review.md#verification-after-fixes):

    --platforms web                 → scope: web (declared) / run: echo lint / run [web]: echo web-tests
    + android/ change, --base main  → scope: android, web (declared: web; widened by diff)
                                      added: android (diff android/app/Main.kt)
    rename android/ → web/          → added: android (diff android/Foo.kt)
    untracked shared/new.ts         → added: android, ios (diff shared/new.ts, unmapped)
    docs/ change                    → scope: web (declared)
    --base nosuch                   → flow_platforms: git merge-base nosuch HEAD failed … [exit 2]
    verfiy typo                     → flow_platforms: platform 'ios': unknown key 'verfiy' … [exit 2]
    verify-app web,android          → missing verify-app: android / run [web]: echo web-e2e
    no .flow.md / template as-is    → none: no verify command configured

Which platforms ran: not applicable to this repo (no `## platforms`). The full suite ran.

Screenshots: none retaken. No UI file changed (`hooks/mod`, `hooks/flow_status.py` and `herdr/` are untouched), per the decision that this is text only.

## Follow-ups
- **Show platforms in the UI**: chips on the band, `/flow-status` and Herdr cards, plus the retakes of `hero.png`, `gate.png` and `status.png` (deferred by decision, 2026-12-01).
- **Worktrees in the repo root** (review advisory 10): `worktrees: <branch>` or `wt-<branch>` has no shared dir to exclude, so those worktrees' files widen to all. This only over-widens; `- ignore` or `.gitignore` covers it.
- **Merge order with `flow/bin-parked-task`**: both bump the version and both edit `templates/flow-config-example.md`. Whichever merges second rebases, re-bumps and resolves the small template conflict. The identical `.flow.md` merges cleanly.
- **Try it on a real monorepo**: the skills' inference and widening steps are prompt-level, so the first real android/iOS/web task will be their first live run.

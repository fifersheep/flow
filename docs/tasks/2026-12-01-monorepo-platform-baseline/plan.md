# Plan — Platform-aware baseline and verify for monorepos

## Intent
In a monorepo (android, iOS and web in one repo), a ticket may touch one, several or all platforms, and flow should run only those platforms' checks. Today `.flow.md` has a single `verify:` line, so every baseline, implement, review, report and wrap run is either everything or a guess. This adds per-platform setup, verify and verify-app commands, a task-level platform scope declared at setup, and widening from the diff so a change that strays into another platform (or into shared code) still gets that platform's setup and tests.

## Acceptance criteria
<!-- every resolver criterion is a unit test in tests/test_flow_platforms.py -->
- [ ] **No section → today's behavior.** A `.flow.md` with `verify:` and no `## platforms` prints `scope: none (no platforms configured)` then `run: <verify>`, exit 0.
- [ ] **Nothing configured is loud.** No `.flow.md`, or no top-level key and no platform key for the kind, prints `none: no <kind> command configured`, exit 0, and no `run` lines. The skills say this means "fall back as today" (flow-start asks for the verify command), never "green".
- [ ] **Declared scope.** With android, ios and web configured, `--platforms web` prints the top-level verify, then web's verify only, in that order. Platform names are case-insensitive (`iOS` = `ios`).
- [ ] **Unknown or malformed fails.** An unknown `--platforms` name, an unknown key under a platform (`verfiy:`), or a platform with no `paths` → message on stderr naming it (and listing the configured platforms), exit 2, no `run` lines.
- [ ] **Diff widening.** `--platforms web --base main` with a committed change to `android/app/X.kt` gives scope android + web, with `added: android (diff android/app/X.kt)`. The same holds for an uncommitted change and for an untracked file.
- [ ] **Renames count both sides.** A committed `git mv android/Foo.kt web/Foo.kt` with `--platforms web --base main` adds android (`--no-renames`).
- [ ] **Unmapped → all; ignored → nothing.** A diff touching `shared/util.ts` widens to all platforms. Paths under the artifacts dir, under the `.flow.md` `worktrees:` base, or matched by `- ignore` widen nothing. A path claimed by both a platform and `- ignore` counts for the platform.
- [ ] **A bad base fails, never narrows.** An unresolvable `--base`, or a git error, → stderr message, exit 2.
- [ ] **Missing scope is visible.** No `--platforms` (or `all`, or blank) in a repo with platforms → every platform, with `scope: all (no --platforms given)` (or `(declared all)`).
- [ ] **Setup and verify-app resolve the same way.** Top-level first, then each scoped platform's. An in-scope platform without that key is named on a `missing <kind>: android` line, so the skill can drive it by hand.
- [ ] **The shipped template parses clean.** `templates/flow-config-example.md`, copied as-is, parses with nothing on stderr and resolves like a repo with no platforms (placeholders are skipped).
- [ ] **Skills are wired.** Grep check: flow-start, flow-implement, flow-review, flow-report and flow-wrap each name `flow_platforms.py commands`. Implement, review, report and wrap pass `--base`. flow-implement and flow-review tell the model to run `commands setup` for `added:` platforms, then record their first verify as a late baseline in `## Deviations` before judging the result.
- [ ] **Full suite green:** `python3 -m unittest discover tests`, `node --test tests/herdr/*.test.mjs`, `claude plugin test .`, `claude plugin validate .`, `python3 scripts/check_version_bump.py main`.

## Approach
A small stdlib-only resolver, `hooks/flow_platforms.py`, that the skills call. Choosing the platforms is a judgment call (the ticket, the description, asking the user), so it stays in the skills. Turning config + scope + diff into commands is mechanical, so it goes in code and gets unit tests, following the design doc's "the model decides, code enforces" split.

CLI: `flow_platforms.py commands <setup|verify|verify-app> [--root DIR] [--platforms a,b|all] [--base REF]`. `--root` defaults to the checkout root of the cwd, and the skills always pass the task's worktree.

Output, as lines:
- `scope: <names> (<why>)`
- `added: <name> (diff <path>)`, zero or more
- `missing <kind>: <names>`, if any
- `run [<platform>]: <command>`, one or more, or a single `none:` line

The model runs each `run` command from the root. Skills invoke it as "`<this skill's base directory>/../../hooks/flow_platforms.py` — run it with `python3`", the same wording `flow/bin-parked-task`'s flow-bin uses. The reviewer subagent has no skill base dir, so flow-review passes it the resolved `run` lines instead.

Config (decided by the user):
```
verify: npm run lint            # cross-cutting; always runs
## platforms
- android
  - paths: android/
  - setup: …   - verify: …   - verify-app: …
- web
  - paths: web/, packages/ui/
- ignore
  - paths: docs/, README.md
```
`paths` are comma-separated: a prefix match, or fnmatch when the path has a glob character.

Diff, with each git call checked (any failure exits 2):
- `mb = git merge-base BASE HEAD`
- `git diff --name-only --no-renames <mb>` (committed and uncommitted tracked changes, both sides of a rename, deletions)
- `git ls-files --others --exclude-standard` (untracked files)

Alternatives considered:
- All the logic in the skills, with no script: untestable, and the model would reimplement path matching on every run.
- The script runs the commands itself: it would hide long test output, and Bash timeouts apply per command anyway.
- On a git failure, widen to all: hides a misconfigured base behind an expensive full run. Failing is clearer.

## Assumptions & open questions
- [answered 2026-12-01] Scope is declared at setup and widened by the diff at implement/review. Unmapped paths → all platforms.
- [answered 2026-12-01] Config is a `## platforms` section; top-level `verify:` stays the always-run cross-cutting check.
- [answered 2026-12-01] Text only: no band, pane, status or Herdr display. No screenshot retakes.
- [answered 2026-12-01] Setup infers the platforms and announces them; it asks only when unclear. flow-start moves "settle platforms" before the baseline (step 5) and passes them as `--platforms`, since workflow.md doesn't exist yet.
- [assumed] `setup` and `verify-app` are per-platform as well as `verify`. A fresh worktree should install only the deps for the platforms in scope (research.md, "Conventional defaults").
- [assumed] A platform the diff adds gets its `setup` run, then a verify recorded as a late baseline in `## Deviations` (red is recorded, not fatal, and a fix is attributed after that). This keeps flow-start's "failures are attributable" rule (`skills/flow-start/SKILL.md:35-36`) for widened platforms. (Critic, Blocking.)
- [assumed] Widening is sticky: added platforms are appended to workflow.md `platforms:`, so later phases see them.
- [assumed] A reserved `- ignore` entry exists so that docs-only changes don't run every platform. The user didn't ask for it, but without it any README edit triggers the full iOS/Android matrix, the cost this task exists to avoid. A platform's claim beats an ignore claim (safer). The reference docs note that untracked junk widens to all and point at `- ignore`.
- [assumed] Blank or missing `platforms:` (in-flight tasks, or setup couldn't tell) means all platforms, said so on the `scope:` line. No format break (`hooks/flow_validate.py:66-102` reads only phase, mode and force), so it's a **minor** bump: 0.14.0 → 0.15.0 (setup asks something new). The critic confirmed the level.
- [assumed] flow-shape doesn't gain a new question. The ticket template gets an optional Platforms line that shaping fills when the scope is already clear. Setup's inference reads it.
- [assumed] No forced full-matrix run before the PR. CI owns that; report.md (full) and the wrap's Quick report (lite) state which platforms ran and which were skipped.
- [open — user, after merge] `flow/bin-parked-task` also bumps the version, adds `.flow.md` (identical, merges clean) and edits `templates/flow-config-example.md` (`tracker-status` and the `## on` comment), so expect a small template conflict as well as the bump. Whichever merges second resolves both.

## Tasks
1. Commit this repo's `.flow.md` (copied from flow/bin-parked-task, per decision log) — files: `.flow.md` — verify: `git show --stat HEAD`.
2. Resolver plus tests, every resolver criterion above — files: `hooks/flow_platforms.py`, `tests/test_flow_platforms.py` — verify: `python3 -m unittest tests.test_flow_platforms -v`.
3. Templates — files: `templates/flow-config-example.md`, `templates/workflow.md`, `templates/ticket.md`, `templates/plan.md` — verify: `python3 -m unittest discover tests` (includes the shipped-template test from task 2). Changes:
   - config example: a commented `## platforms` example with `- ignore`
   - workflow template: a `platforms:` key
   - ticket template: an optional Platforms line
   - plan template: the Machine verification line refers to the resolver
4. Skills — files: `skills/flow-start/SKILL.md`, `skills/flow-implement/SKILL.md`, `skills/flow-review/SKILL.md`, `skills/flow-report/SKILL.md`, `skills/flow-wrap/SKILL.md`, `skills/flow-shape/SKILL.md` — verify: the grep in the "Skills are wired" criterion; `claude plugin validate .`. Changes:
   - flow-start: settle platforms before the baseline; baseline via the resolver; the `none:` fallback
   - flow-implement: final verify with `--base`; `added:` → setup + late baseline + `platforms:` update
   - flow-review: the same; resolved lines go to the reviewer; `missing verify-app` → drive by hand
   - flow-report and flow-wrap: evidence states the scope, what ran, and what was skipped
   - flow-shape: fill the ticket's Platforms line when clear
5. Docs plus version: a README Configuration bullet; a docs/reference.md Platforms section (config, scope, widening, ignore, the untracked-files note) with `platforms` added to the frontmatter list at `docs/reference.md:13`; bump to 0.15.0 in all three fields — files: `README.md`, `docs/reference.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` — verify: `python3 scripts/check_version_bump.py main`.

## Out of scope
- Platform chips in the band, pane, /flow-status or Herdr cards, and the screenshot retakes they'd need (user decision; a follow-up).
- Auto-detecting platform commands from the repo layout. Setup may suggest a section but writes nothing without asking.
- Dependency-graph awareness (Nx or Turborepo style). Path zones plus "unmapped → all" stand in for it.
- Running checks in parallel across platforms.
- A `--json` output (the tests call the functions directly).

## Verification
- Machine: `python3 -m unittest discover tests -v && node --test tests/herdr/*.test.mjs && claude plugin test . && claude plugin validate . && python3 scripts/check_version_bump.py main`.
- Outcome: build a throwaway monorepo in the scratchpad (`android/`, `ios/`, `web/`, `shared/`, `docs/`, plus a `.flow.md` whose commands are `echo` stand-ins) and run the resolver for each case, pasting every output into review.md. Cases:
  - no section
  - no `.flow.md`
  - `--platforms web`
  - `--platforms web --base main` after an `android/` change
  - the same after a rename out of `android/`
  - an untracked `shared/` file
  - a `docs/` change
  - a bad `--base`
  - a typo'd key
  - no `--platforms`

  Also read the flow-start skill diff end to end, as if starting "web: fix login" in that repo, and confirm every step says what to run.

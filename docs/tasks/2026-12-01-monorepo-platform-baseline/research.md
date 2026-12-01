# Research — platform-aware baseline for monorepos

## Findings

**How verify runs today: one command, run by the model, never by hook code.**
- Config: `.flow.md` has single-line keys `verify:`, `verify-app:` and `setup:` (`templates/flow-config-example.md:3-5`). Nothing in `hooks/` parses them. The only `.flow.md` readers in code are `artifacts_dir` (`hooks/flow_common.py:61-67`, a regex on one key) and `parse_on_section` (`hooks/flow_events.py:41-65`, the `## on` section, with `<!-- -->` stripped and `{{` placeholders skipped).
- Where the verify commands are used. All of these are instructions in prompts:
  - baseline: `skills/flow-start/SKILL.md:33-36` runs `setup`, then `verify`, and records pass/fail in `Next action`. A red baseline is recorded, not fatal.
  - end of implementation: `skills/flow-implement/SKILL.md:31`.
  - review: `skills/flow-review/SKILL.md:8-10` passes verify to the reviewer, and `:18-20` re-runs verify, then `verify-app`.
  - report evidence: `skills/flow-report/SKILL.md:11`, which pastes the actual verify output.
  - wrap: `skills/flow-wrap/SKILL.md:12`.
  - plan template: `templates/plan.md:24,30` (each task's verification step, and the Machine verification line).
- So scoping verify is mainly a change to the skills and the config template, plus code wherever we want determinism.

**Existing pattern for mapping paths in config.** `## domain-agents` maps a path to an agent, as `- lib/ui/ → bee-ui` (`templates/flow-config-example.md:18-20`), and is used by `skills/flow-implement/SKILL.md:25-29` ("if .flow.md maps the task's file zone…"). It's a precedent for a section that maps a zone to something else. Nothing in code parses it, only the prompt.

**Frontmatter is open.** `parse_frontmatter` (`hooks/flow_common.py:24-33`) builds a plain dict. The validator only reads `phase`, `mode` and `force` (`hooks/flow_validate.py:66-102`). An optional `platforms:` key in workflow.md frontmatter wouldn't break any validator or an in-flight task. `flow_status.py:98-121` copies the keys it wants into the snapshot (e.g. `ticketId`), so adding a key shows nothing until something reads it.

**Where a ticket's platforms could come from.**
- Ticket: `ticket-id` and the tracker MCP (`templates/tracker-sync.md`). Its labels and title are already readable at setup step 2 (`skills/flow-start/SKILL.md:19-24`).
- The task description: free text such as "android: fix login crash".
- The plan: every task names its files (`templates/plan.md:22-24`), so the planned platforms follow from the planned paths.
- The diff: `<default-branch>...HEAD`, already used by review (`skills/flow-review/SKILL.md:8`). This is the ground truth for what was touched.
- Shaping: `templates/ticket.md` has no platform field today. flow-shape writes the tickets, so this is where a ticket would declare its platforms.

**This repo's own config.** `.flow.md` (committed on this branch, copied from `flow/bin-parked-task`) chains four checks with `&&` in one `verify:` line. The same chaining is how a monorepo has to write "everything" today.

**Tests.** `tests/` is a unittest suite of 218 tests that exercises the hooks as subprocesses. Skills (prompts) have no tests. Any resolver logic written in Python (`hooks/`) is testable, while logic that lives only in a skill isn't.

## Constraints & prior art

- **Backward compatibility (CLAUDE.md, "Version bumps").** A repo with only `verify:` must behave exactly as it does today. Changing what the workflow asks of the user (e.g. asking which platforms at setup) is a **minor** bump. Breaking the config or state format would be **major**, so new config must be purely additive.
- **Baseline runs before any diff exists.** At setup the scope can only come from what's declared (ticket, description). A diff can widen it later, but there's nothing to widen from at setup.
- **Shared code.** A monorepo usually has shared paths (`shared/`, `packages/core`, root build files). A change there can break every platform. Prior art agrees: Nx `affected` treats "global" files (root config, lockfiles) as touching every project; Turborepo `--filter=...[<ref>]` follows the dependency graph; GitHub Actions monorepos use `paths` filters (dorny/paths-filter) with shared paths listed under every platform. The common safe default is that **a changed path matching no platform's zone runs everything.** This is background knowledge, not web-researched; the conventions are stable and well known.
- **Herdr panel and rail.** Showing platforms on the band, pane or Herdr cards means retaking `hero.png`, `gate.png` and `status.png` (CLAUDE.md, "README images"). That costs about 6 minutes of shooting plus image review.
- **The model decides, the hook enforces** (`docs/design.md`). Picking platforms is a judgment call, so it belongs to a skill. Turning platforms into commands (`.flow.md` + platforms → commands) is mechanical, so it can be a small `hooks/` script and be unit-tested.

## Open questions (triaged)

Code-resolvable (resolved above):
- Will an extra frontmatter key break anything? No (`flow_validate.py:66-102`).
- Does code parse `verify`? No, only the skills do.

Conventional defaults (recorded, carried to the plan's Assumptions):
- A plain `verify:` keeps today's meaning. With platforms configured, `verify:` (if set) is the cross-cutting check that always runs (lint, shared tests), and each scoped platform's verify runs alongside it.
- `setup` and `verify-app` can be per-platform as well as `verify`. A fresh worktree should install only the deps for the platforms in scope (e.g. no Gradle sync for a web-only ticket).
- A changed path outside every platform's zones means all platforms.
- No auto-detection of platform commands from the repo layout. If `.flow.md` has no platforms, flow behaves as it does today. flow-start may suggest a platforms section when it sees `android/`, `ios/` and `web/`, but writes nothing without asking (same as the existing "offer to save a .flow.md").
- `templates/ticket.md` gains an optional Platforms line, so shaped tickets declare their scope.
- No forced full-suite run before the PR. CI owns the full matrix, and the report says which platforms were run, so the scope is visible.

Shape-changing (asked in one round; answers go in the decision log):
1. Where the scope comes from: declared at setup only, the diff only, or declared at setup and widened by the diff.
2. How platforms are written in `.flow.md`.
3. Whether platforms show on the rail, pane or Herdr cards (decides whether screenshots are retaken).
4. At setup: infer the platforms and announce them, or always ask.

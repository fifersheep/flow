# Platforms — shared contract

How flow runs `setup`, `verify` and `verify-app` once a task exists. Used by
`flow-implement`, `flow-review`, `flow-report` and `flow-wrap`. `flow-start`
runs the baseline itself (its step 6) because workflow.md doesn't exist yet.

In a repo without `## platforms` in `.flow.md`, all of this comes down to
running the single top-level command, as before. The resolver prints just
that one command.

## Ask the resolver

The resolver is `<the calling skill's base directory>/../../hooks/flow_platforms.py`.
Run it with `python3` from anywhere:

    python3 <resolver> commands <setup|verify|verify-app> \
        --root <task checkout> --platforms <workflow.md platforms:> --base <default branch>

- `--root` is the task's worktree (workflow.md `worktree:`), or the repo root on
  a plain branch. Never the main checkout for a worktree task: that would read
  the wrong `.flow.md` and diff the wrong tree.
- Omit `--platforms` when `platforms:` is blank. The output then says
  `all: no --platforms given` and runs every platform.
- `--base` is the default branch. With it, the diff since the merge base
  widens the scope.

## Read what it prints

| line | meaning | do |
|---|---|---|
| `scope: …` | the platforms this run covers, and why | quote it wherever you report verify output |
| `added: <p> (diff <path>)` | the diff touched a platform the task didn't declare (`unmapped`: a path no platform claims, so all were added) | see **Widening** before judging the run |
| `missing <kind>: <p>` | in scope, but that platform has no such command | verify-app: drive that platform's change by hand. verify: say so in the report |
| `run: …` / `run [<p>]: …` | the commands to run | run each from `--root`, in order, and capture its output |
| `none: …` | nothing is configured for this kind | verify: ask the user for a command. Never record a run that ran nothing as green. verify-app: drive by hand |
| exit 2, stderr | `.flow.md` is malformed, a platform name is unknown, or git failed (e.g. a bad base) | stop, show the message, and fix it with the user. Never fall back to running less |

## Widening

An `added:` platform has had no baseline, and in a fresh worktree it has no
dependencies installed. Before you treat its verify result as yours:

1. Run its setup: `commands setup --platforms <added> --root <checkout>`,
   without `--base`, and every `run [<added>]` line it prints.
2. Append the platform to workflow.md `platforms:`. Widening is sticky, so
   later phases see it.
3. Record one line in `## Deviations`:
   `- <date> platforms: added android (diff android/app/X.kt)`.
4. If its verify is red, find out whether it was already red. Make a
   temporary detached worktree at the merge base
   (`git worktree add --detach <scratch dir> $(git merge-base <default branch> HEAD)`),
   run that platform's setup and verify there, record the result next to the
   deviation line as its late baseline, then `git worktree remove` it. If it
   was red there too, it isn't a regression. If it was green there, it is.

A blank `platforms:` already means all, so it never widens.

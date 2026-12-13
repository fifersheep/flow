# flow reference

The details behind the [README](../README.md). The reasoning behind the
design is in [design.md](design.md).

## Task state

Each task is a folder under the artifacts dir (`docs/tasks/` unless `.flow.md`
says otherwise), named `<date>-<slug>`:

| File | Written by | Holds |
|---|---|---|
| `workflow.md` | every phase | frontmatter (task, mode, phase, platforms, branch, worktree, ticket, dates), next action, decision log, progress checklist, deviations |
| `research.md` | research (full mode) | findings with file:line references, constraints, open questions |
| `plan.md` | planning | intent, acceptance criteria, approach, assumptions, file-level tasks, verification |
| `report.md` | reporting (full mode) | what was built, with real command output |

Wind-down's workflow feedback is not part of the task folder: it goes to a
private inbox outside the repo (see [Workflow feedback](#workflow-feedback)).

`workflow.md` is the only thing `/flow` routes on. Templates are in
[`templates/`](../templates/).

## The validator

`hooks/flow_validate.py` runs before every Write, Edit and Bash call. On a
task's `workflow.md` it checks the phase change:

- the phase must be legal for the task's mode, and a new `workflow.md` starts
  at `setup`;
- no phase may be skipped;
- `implementation` needs a dated `gate 1:` entry in the decision log (the
  skills write `- 2026-10-13 gate 1: plan approved by user`) and a filled
  Assumptions section in `plan.md` (a plan that made no judgment calls writes
  `- none — <reason>`);
- `wind-down` needs a dated `gate 2:` entry.

On any other file in the repo, it refuses code edits while the task on that
branch is before implementation, or in reporting with gate 2 pending. Flow's
own files (the task folder, `.flow.md`) stay writable, and so does anything
outside the repo, such as `/tmp`.

A Bash command is held to the same rule for the files it visibly writes.
`hooks/flow_shell.py` reads the command before it runs (quotes, `&&`, `;`,
pipes, newlines, heredocs, `cd X &&`, `bash -c`) and picks out:

- redirects: `>`, `>>`, `>|`, `&>`, `>&file`;
- `tee`, `sed -i`, `perl -i`, `mv`, `cp`, `ln`, `rm`, `touch`, `mkdir`,
  `truncate`, `dd of=`;
- `git apply` and `patch` (the tree they run in), `git restore`,
  `git checkout -- <path>`;
- a `python -c`, `node -e` or `ruby -e` that opens a literal path for writing.

Each path is resolved from the hook's `cwd` and decided like a Write: refused
inside a locked checkout unless it's the task folder or `.flow.md`. Paths
outside any checkout (`/tmp`, `/dev/null`) are never locked, and reads, test
runs, `git switch`/`commit`/`worktree`, and installs aren't writes to it. The
refusal names the file and how it was written:

    flow: task 'demo' is in phase 'planning' — code edits are locked until
    gate 1 (plan approval) is recorded in …/workflow.md; this command writes
    src/a.py (via >)

It's a heuristic, not a sandbox: a path in a variable, a script file, `xargs`,
`find -exec` or a build tool writes where it can't see, and a command it can't
parse is allowed. `force: true` in the frontmatter switches the validator off
for that task.

### The task record at the PR

The skills commit the task folder at every phase change, and implementation
commits each Progress tick with the code it ticks, so the record is never
more than a phase behind the branch. `hooks/flow_record.py` holds the PR
steps to it. The same reading finds them in a command (`cd X &&`, `env`,
`bash -c`):

- `gh pr create` for a branch a task claims (`--head`, or the branch checked
  out) is refused while the task folder has uncommitted or untracked files,
  or while the branch has no upstream or is ahead of it. Claude's shell
  can't answer gh's push prompt, so the skills push first.
- `gh pr merge [<number> | <url> | <branch>]` asks `gh pr view` for the PR's
  head commit and reads the task record there, matched on `branch:`. It's
  refused unless that record says `phase: complete` and has a dated
  `gate 2:` line; when a task in a local checkout claims the branch but the
  head commit has no record for it (the folder was never committed); and
  when the head commit isn't in the clone (fetch, then merge).
- `git merge <ref>`, the lite-mode local merge, gets the same check at
  `<ref>` when the branch receiving it is one no task claims (the default
  branch, in practice; a `git checkout main &&` earlier in the command
  counts). Merging into a task's own branch, to catch up with its remote or
  to stack on another task, isn't held.

A branch no task claims isn't flow's, and passes. So does a PR in another
repo (`-R`, `GH_REPO=`), and anything the check can't find out: no `gh`, no
network, a git error. `force: true` in the record at the head, or in any
local copy of it, lets the merge through. The check reads the head when the
command runs; a push between that and the merge isn't seen.

## Workflow feedback

Wind-down (flow-wrap step 1b) leaves one file per task on how Flow went:
friction, missing steps, what worked, ideas, each with its evidence.
`hooks/flow_feedback.py` does the mechanical half:

- `evidence --task <task dir>` prints the task's `[flow]`-tagged lines,
  Deviations, gate lines, phase transitions (backward moves marked, read from
  the task branch's history while it exists) and the validator refusals logged
  for its repo and branch. After a squash merge with the branch gone, the
  transitions say "history unavailable".
- `save [--project P] --task SLUG` writes the draft from stdin to
  `<inbox>/<date>-<project>-<slug>.md`. The project defaults to the main
  checkout's folder name, from a worktree too.

**The inbox is private.** It is `$FLOW_FEEDBACK_DIR`, else
`~/.local/share/flow/feedback/`. Feedback names the projects it came from, so
`save` refuses an inbox inside a git work tree, and nothing commits it. A bare
dotfiles repo using `--work-tree=$HOME` can't be detected; point
`FLOW_FEEDBACK_DIR` elsewhere if you use one. `save` also refuses a second file
for the same task unless `--replace`: a deferred merge re-enters wind-down.

**Tag friction as it happens.** A decision-log or Deviations line about Flow
rather than the task carries `[flow]` after the date (`- 2026-07-05 [flow] …`),
so it survives a compaction and still parses as a gate line if it is one.

**The refusal log.** Every validator refusal appends a JSON line (`ts`,
`repo`, `branch`, `tool`, `reason`) to `~/.cache/flow/refusals.jsonl`, rolled
over to `.1` past 1 MB. Logging runs only on a refusal and can't change one.

**`/flow retro`** reads the inbox and earlier retros (`<inbox>/retros/`),
groups items into problems, and keeps those two or more tasks reported. For
the ones you pick it prints a `/flow start` description in general terms, with
no project names, ticket ids, people or paths, because the task that follows
commits its record to Flow's own repo. It records what it found in
`<inbox>/retros/<date>.md` so nothing is proposed twice, and writes nothing to
any repo.

## Tracker sync

With `tracker:` in `.flow.md` and a `ticket-id:` on the task, flow moves the
ticket at three points: In Progress at setup, In Review when the PR opens,
Done on merge. Wind-down warns if the ticket has drifted from where it should
be. Status names can be overridden in `## tracker-status`.

A failed move is never fatal: it's recorded under Deviations and announced,
and the phase carries on. Contract: [`templates/tracker-sync.md`](../templates/tracker-sync.md).

## Platforms

In a monorepo, a `## platforms` section in `.flow.md` gives each platform its
paths and its own `setup`, `verify` and `verify-app`. A reserved `ignore` entry
claims paths that should never pull a platform in:

    verify: npm run lint                  # cross-cutting; runs for every task
    ## platforms
    - android
      - paths: android/
      - verify: cd android && ./gradlew testDebugUnitTest
    - web
      - paths: web/, packages/ui/
      - verify: npm --prefix web test
    - ignore
      - paths: docs/, *.md

Setup settles which platforms a task is for, records them as `platforms:` in
workflow.md, and runs the baseline for those alone. It takes them from the
ticket's labels or title, or the description, and asks only when nothing says.
From then on every verify also reads the diff against the default branch:

- a changed file under another platform's paths adds that platform;
- a changed file that no platform or `ignore` claims (shared code, root build
  files) adds every platform;
- the task folders and the worktrees dir never add anything.

An added platform gets its setup run, is appended to `platforms:` and is noted
under Deviations. If its tests are red, they're re-run at the merge base to
tell a regression from a red baseline. Renames count on both sides, and so do
uncommitted and untracked files. A stray untracked file outside every
platform therefore runs everything; claim it under `ignore` (or `.gitignore`
it) if that's not what you want. A blank `platforms:`, as on tasks started
before this existed, means every platform.

`hooks/flow_platforms.py` does the resolving, and the skills run what it
prints. It exits 2 on a malformed section, an unknown platform name, or a base
git can't resolve, because silently running less than the diff needs is the
failure it exists to prevent. Without a `## platforms` section, verify is the
single command it always was. Contract: [`templates/platforms.md`](../templates/platforms.md).

## Per-phase commands

An `## on` section in `.flow.md` maps a phase to a shell command, run once when
a task enters that phase, from the repo root, with the task in `FLOW_*`
environment variables (`FLOW_PHASE`, `FLOW_TASK`, `FLOW_BRANCH`,
`FLOW_WORKTREE`, …). A PostToolUse hook (`hooks/flow_events.py`) runs them,
never the skills.

They're side effects only: a failure is reported and dropped, never fatal and
never a gate. `.flow.md` is checked in, so its commands run for anyone who runs
flow in that repo.

## The display mod

`hooks/mod/` is a Claude Code mod. Every view reads one snapshot,
`hooks/flow_status.py --cwd <dir>`, built on the same parsing the validator
uses, so the picture can't disagree with the gates. It refreshes at session
start, after edits, shell commands and turns, and every 5 seconds while the
repo has tasks.

- **The rail**, above the prompt: phases, gates, progress, next action. At a
  waiting gate the frame turns straw and offers open plan / approve / request
  changes. Those only draft the reply; you press Enter.
- **`/flow-pane`**: Progress, Plan, Decisions, Deviations, Tasks (1–5).
- **`/flow-status`**: the same as text, with no model turn.
- **Toasts** when a phase moves, a gate opens or is approved, a deviation is
  recorded, or the validator refuses an edit or a shell write.
- **The status line and the spinner** carry the phase.

Colour has one meaning each: periwinkle (ANSI 67) is where the task is, sage
(108) is done, straw (186) is waiting on you, rose (210) is blocked or a
deviation; dim is not reached yet. The terminal gets the ANSI-256 index
itself, since hex there is downsampled to a different colour.

## Opening a worktree

`t` / `/flow-term [task]` opens a terminal there, and `e` / `/flow-code [task]`
your editor. A task is named by slug, folder or ticket id. With none named it's
the session's task, else the session's own checkout. `hooks/flow_open.py` does
the opening.

| Setting | Values |
|---|---|
| `terminal` | `iterm-split` (default), `iterm-tab`, `iterm-window`, `terminal`, `warp`, `tmux`, `herdr` |
| `editor` | `vscode` (default), `cursor`, `zed` |
| `splitSide` | `right` (default), `left`, `top`, `bottom` |
| `splitSize` | the new pane's share of Claude Code's pane, 10–90 (default 50) |

`iterm-split` splits the pane Claude Code runs in, found by `ITERM_SESSION_ID`,
so it lands there even when another tab has focus. iTerm's AppleScript only
splits right or below at half; anything else goes through iTerm's Python API
(`hooks/flow_iterm.py`), in a venv flow creates in `~/.cache/flow/iterm2-venv`
with the `iterm2` package from PyPI, on first use. If the API is off or the
install fails, flow splits right or below at half and says why.

`/flow-term setup` checks what the chosen split needs: Claude Code running in
iTerm, the API setting, the package (installing it if missing), and a test
connection. Each missing piece comes with its fix.

## In Herdr

[Herdr](https://herdr.dev) runs every terminal in herdr-core and names the
session's own in `HC_TERMINAL_ID`. When that's set and `herdr-app` is on
PATH, flow uses it (`hooks/flow_herdr.py`):

- **The split.** `herdr` splits the pane Claude Code runs in, through
  `herdr-app do`, and so does the default `iterm-split` when the session
  isn't in iTerm. Herdr splits right or down at half: `left` and `top` swap
  the new pane across, and `splitSize` doesn't apply. `/flow-term setup`
  says which split it will make.
- **Labels.** Every write to a `workflow.md` labels the session's terminal
  with `hc label`, the session's start labels the task it's on, and its end
  takes them off. A Herdr mod reads them live from `terminals()[i].labels`:

  | Label | Value |
  |---|---|
  | `flow.task` | the task's slug |
  | `flow.phase` | its phase |
  | `flow.mode` | `full` or `lite` |
  | `flow.progress` | `done/total` of the Progress checklist; absent when it's empty |
  | `flow.gate` | the waiting gate's number; absent when no gate waits |
  | `flow.dir` | the task's folder |
  | `flow.version` | the flow labelling the session; the start puts it on, task or not |

  A completed task keeps only `flow.task` and `flow.phase=complete`. Like
  the rest of the mod, they're display: a failed label never touches the
  session or a gate.
- **The panel.** `herdr/flow/` is a Herdr mod. `/flow-herdr install` copies
  it to `~/.config/herdr-app/mods/flow/` with a `flow.json` naming the
  plugin's folder, so it can read flow's snapshots; `/flow-herdr` opens
  it beside the session's own pane; `/flow-herdr remove` takes it away.
  Each session's start refreshes an installed copy when the plugin is
  newer, and never installs one you didn't ask for.

  It shows a card per task: every active task in the repos of the agents
  labelled with one, and in the repo you're in. When the focused folder
  isn't in a repo but holds some (a project folder with an app's repos in
  it), it reads the repos directly under it that have flow tasks. A card
  has the phase rail (the current phase breathes while its agent works),
  the checklist's progress, the next action, deviations, the sessions on
  it, and a straw block while a gate waits, with **Go to agent**. Click a
  card for its progress, plan (as markdown), decisions and deviations;
  every open flow panel shows the same card open, on the same tab. It
  never answers a gate: that stays in the session, where the validator
  holds it.

  The cards sit in groups, and the header's **repo | manual** switch picks
  how. By repo, each repo gets a group, and a worktree's tasks go in its
  repo's group. A repo with a waiting gate comes first. Manual is for work
  that spans repos: in this mode each card has a **group ▾** menu that puts
  it into one of your groups or into a new one you name, or takes it out
  again. Groups stay in the order you made them, and cards in no group come
  last. An empty group stays until you remove it with **×**. Click a
  group's heading to fold it. Herdr's shared state (`flow.groups`) holds
  the switch, the groups and the folded headings, so every panel copy
  agrees and they last through a restart.

  Claude Code reads a plugin's hooks when a session starts, so a session
  started before flow was updated runs the old ones and labels nothing.
  The panel lists those sessions (a Claude Code agent with no flow
  label): restart each with `claude --continue`, and they show.

- **The boards.** The same tasks across a whole Herdr tab, two ways, each
  its own tab: `/flow-herdr board` (or the panel's **▦ board**) opens
  **flow · stages**, `/flow-herdr next` opens **flow · next up**, and each
  board's header opens the other. Asking again shows the tab already in the
  shown space rather than making another.

  A board reads one folder: that repo, or, in a folder of repos such as
  `~/dev`, every repo directly under it. Its header shows it (**in ~/dev ▾**),
  and that menu moves both boards: to a folder used before, the folder's
  parent, a space's folder, or one you type (`~/…` or a full path).
  `/flow-herdr board` or `next` moves it too, to the session's folder. A
  board tab has no terminal of its own, so until either sets one it reads
  the space's folder. The folder and the recent ones are kept in
  `~/.cache/flow/herdr-board.json`.

  The boards don't need a Claude Code session. `/flow-herdr keys`, once,
  binds **⌘⇧B** (stages) and **⌘⇧U** (next up) in Herdr's `keys.json`,
  leaving any key you already use alone. A board opened while its tab is
  already open closes itself and shows that tab. Editing `keys.json` makes it
  yours: Herdr stops adding its new default shortcuts to it on upgrade.

  *Stages* has a lane per repo, or per group you made (the same **repo |
  manual** switch as the panel), across **Shape** (setup to plan review),
  **Gate 1**, **Build** (implement to report), **Gate 2** and **Land**
  (wrap, done). A gate is a column of its own, straw and dashed, so a task
  waiting on you stands in it. A gate counts as yours once the task's agent
  stops: flow enters plan review and reporting before their work is done
  (the critic, the report and PR), so until then the task stays in Shape or
  Build, and in Agent working. The panel's straw gate block and its
  "waiting on you" counts follow the same rule. Each task is a chip: its name, where it is,
  how far through the checklist, and its deviations. A lane's heading folds
  it; the board's folds are its own, apart from the panel's groups.

  *Next up* sorts by who has to act: **Needs you** (a gate is open, then
  tasks whose agent has stopped — blocked, done or idle — the longest wait
  first), **Agent working**, **Parked** (active, no session on it) and
  **Done**. Its cards are the panel's cards.

  On both, tasks completed in the last seven days show as one line each
  under Land or in Done. Click a chip or a card for the whole card, which
  opens over the board's right side without narrowing it, with its tabs and
  **Go to agent**. Like the panel, a board shows and goes to the agent; the
  gates are answered in the session.

- **Sessions from a board.** Along the bottom of both boards:
  - **The start bar** starts a task: type it (a ticket ID first if it has
    one), pick the repo (any repo in the board's folder, tasks or not;
    those with tasks come first, and a long list has a filter: Enter takes
    the first match) and
    **suggest | full | lite**, then **Start** or Enter. It opens a tab
    running `claude "/flow <your text>"`, adding "(run this lite)" or
    "(run this full)" when you picked one, so setup doesn't ask. From then
    on the session is yours: when it asks something, the task shows under
    Needs you and **Go to agent** takes you to type there. The repo and
    mode are remembered in Herdr's shared state (`flow.start`).
  - **The tray** (✓ N finished sessions) lists complete tasks whose
    session is still open, with **Go**, **End** and **End all**.

  On a card (the panel's too), a stopped session has **End session**:
  one click when its task is complete, **End session…** asking first when
  it isn't. Ending types `/exit` into Claude Code, waits for it to quit,
  then closes its pane (`flow_herdr.py end`). It never touches the task:
  workflow.md, the branch and the worktree stay, and an unfinished task
  moves to Parked. A session that's working isn't offered it, and one
  waiting on an answer from you says "answer it first", since `/exit`
  would land in the question. A parked task has **Resume in a new tab**:
  `claude "/flow"` in the task's own checkout, where `/flow` finds it.

  While a copy of the panel or a board is running (open in any tab, or opened once and
  hidden), it posts a Herdr notification when a gate opens, a phase moves
  or a task completes, unless you're looking at that agent. Clicking one
  goes to the agent. A gate's notification waits until the agent on that
  terminal stops working, the same rule as the boards: entering plan review
  is a phase note, and "Gate 1 · approve the plan" comes when the critic is
  done. Each gate is announced once, so talking to the agent while it waits
  doesn't announce it again. Herdr starts a mod the first time it's shown,
  so the notifications start once the panel has been on screen.

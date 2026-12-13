# flow

**A phased development workflow for Claude Code, with gates a hook enforces.**
Research, plan, approve, implement, review against the plan, approve the merge,
wind down: each step leaves its state in a file, so any session can pick the
work up, and Claude can't edit code until you've approved the plan.

![The flow rail above Claude Code's prompt: a task mid-implementation, 3 of 7 steps done, one deviation recorded](docs/images/hero.png)

## Why flow

- **Gates, not good intentions.** A PreToolUse hook refuses code edits before
  you approve the plan (gate 1), and refuses skipping a phase. It isn't a line
  in a prompt that a long session can forget.
- **State lives in the repo.** Each task is a folder with `workflow.md` (phase,
  decisions, progress, deviations) and `plan.md`, committed at every phase
  change, so it rides in the task's own PR. Close the session, compact,
  switch machines: `/flow` resumes where the file says.
- **Plans that say what they assumed.** Gate 1 also requires the plan to list
  its assumptions, so implementation never starts on a guess nobody saw.
- **You can see where you are.** A coloured rail above the prompt, a pane with
  the plan and checklist, and toasts when anything moves.

![Approving gate 1: the straw-framed rail offers approve, which drafts the reply; Enter sends it, flow records the gate and the rail turns to implementation](docs/images/gate.gif)

## How it works

```mermaid
flowchart LR
  S[setup] --> R[research] --> P[planning] --> PR[plan-review]
  PR --> G1{{"gate 1 · you approve the plan"}}
  G1 --> I[implementation] --> CR[code-review] --> RP[reporting]
  RP --> G2{{"gate 2 · you approve the merge"}}
  G2 --> W[wind-down] --> C[complete]
```

- **Full mode** runs every phase. **Lite mode**, for small, well-understood
  work, skips research and the report; gate 2 then follows code review. Setup
  recommends one and you confirm.
- **Gate 1** comes after a critic agent has attacked the plan once. **Gate 2**
  comes with a report built from real command output and an open PR.
- Each task gets its own branch, and a worktree if your `.flow.md` asks for
  one.
- Approval is always your own message. Flow records it in the decision log,
  and the validator checks that line before it lets the phase move on.
- **Wind-down leaves feedback on Flow itself**, drafted from the task's
  record, in a private inbox outside every repo. `/flow retro` turns problems
  that recur across tasks into `/flow start` descriptions, so Flow improves on
  evidence.

## See where you are

All of this is drawn by a Claude Code mod in `hooks/mod/`. It's display only:
with mods switched off, flow's phases and gates work exactly the same.

**The rail.** Every phase and gate, the progress bar, and the next action,
above the prompt. Periwinkle is where the task is, sage is done, straw is
waiting on you, rose is a deviation or a block.

![The rail at gate 1: framed in straw, with open plan, approve and request changes](docs/images/gate.png)

At a gate the frame turns straw and offers **open plan**, **approve** and
**request changes**. They only draft the reply into the prompt; you press
Enter.

**Blocked, visibly.** When the validator refuses an edit, the reason is in the
transcript and in a toast.

![Claude tries to edit src/server.ts before gate 1; the flow validator refuses it, and the rail shows gate 1 waiting](docs/images/blocked.png)

**`/flow-pane`.** Progress, the plan, the decision log, deviations, and every
task across the repo's worktrees, on tabs 1 to 5.

| Progress | Tasks |
|---|---|
| ![The pane's Progress tab: phases, next action, checklist and a deviation](docs/images/pane-progress.png) | ![The pane's Tasks tab: two active tasks, one at gate 1 in another worktree, and one complete](docs/images/pane-tasks.png) |

**`/flow-status`.** The same picture as text, with no model turn.

![/flow-status output: each phase with its state, the next action, a deviation, and other active tasks](docs/images/status.png)

## Work in the worktree

Press `t` on the rail (or the pane, or run `/flow-term [task]`) and flow opens
a terminal in that task's worktree, split beside Claude Code. `e` (or
`/flow-code [task]`) opens the worktree in your editor. Nothing opens unless
you ask.

![A terminal split opened beside Claude Code by pressing t, in the task's worktree](docs/images/split.png)

By default that's an iTerm split on the right and VS Code. The terminal,
editor, split side and split size are settings. For any split iTerm's
AppleScript can't make, flow uses iTerm's Python API, and `/flow-term setup`
checks what that needs and tells you how to fix anything missing. In the
[Herdr](https://herdr.dev) app, flow splits Herdr's pane instead, and
`/flow-herdr install` adds a native Herdr panel of every flow task across
your sessions, two board tabs (by stage, and by who's next) that also
start, resume and end sessions, and notifications when a gate opens. See
[In Herdr](docs/reference.md#in-herdr).

![/flow-term setup: a checklist confirming iTerm, its Python API, the helper package and a connection](docs/images/setup.png)

## Install

```
/plugin marketplace add fifersheep/flow
/plugin install flow@flow
```

Then, in a repo:

```
/flow add per-user rate limits to the public API
```

## Requirements

- Claude Code with mods; tested on 2.1.296. Without mods you lose the
  pictures, not the workflow.
- Python 3.9 or later, and git.
- For the terminal button: macOS with iTerm, Terminal or Warp, or any OS
  inside tmux or Herdr. iTerm splits other than right or below at half need iTerm's
  Python API (Settings → General → Magic → Enable Python API).

## Commands

| Command | What it does |
|---|---|
| `/flow <description>` | Start a task: branch, worktree, task folder, mode |
| `/flow` | Resume the task on this branch, or choose between several |
| `/flow status` | List active tasks |
| `/flow shape <idea>` | Brainstorm an idea into agreed tracker tickets (before any task exists) |
| `/flow retro` | Read the workflow feedback inbox and propose Flow changes for problems that recur |
| `/flow-status` | Where the task stands, with no model turn |
| `/flow-pane [tab]` | Open the pane: `progress`, `plan`, `decisions`, `deviations`, `tasks` |
| `/flow-term [task \| setup]` | Terminal in a task's worktree, or the split's setup checklist |
| `/flow-code [task]` | Open a task's worktree in your editor |
| `/flow-herdr [install \| remove \| board \| next \| keys]` | In Herdr: open the flow panel beside the session, a board tab, install or remove it, or bind ⌘⇧B / ⌘⇧U to open the boards |

## Configuration

**Per repo:** a `.flow.md` at the root, checked in. Copy
[`templates/flow-config-example.md`](templates/flow-config-example.md). It sets:

- the verify command and where task folders and worktrees go
- optional platforms for a monorepo (`## platforms`): each one's paths and
  checks, so a task runs only the platforms it touches, plus any its diff
  strays into
- optional tracker sync: moves the ticket to In Progress, In Review and Done as
  the task moves
- optional per-phase shell commands (`## on`), run once when a task enters a
  phase

**Per person:** the plugin's settings, in `/config`.

| Setting | Default | Options |
|---|---|---|
| Terminal | `iterm-split` | `iterm-split`, `iterm-tab`, `iterm-window`, `terminal`, `warp`, `tmux`, `herdr` |
| Editor | `vscode` | `vscode`, `cursor`, `zed` |
| Split side | `right` | `right`, `left`, `top`, `bottom` |
| Split size (%) | `50` | 10–90, of Claude Code's pane |

**Escape hatch:** `force: true` in a task's `workflow.md` frontmatter lifts its
gates. It's for you, not Claude: flow's skills never set it, though the
validator doesn't stop an edit that does.

## What the gates do and don't cover

The validator watches Claude's Write and Edit tools and its shell commands.
Through Write and Edit, a code edit before gate 1, or while gate 2 is
pending, is refused, as is a phase change that skips a step or lacks its
gate line. A shell command is read before it runs, and the common ways of
writing a file (a redirect, `tee`, `sed -i`, `mv`/`cp`/`rm`/`touch`,
`git apply`, `git checkout -- <path>`, a `python -c` that opens a file for
writing) are held to the same rule. Reads, test runs, git, installs and
writes outside the repo pass.

The PR steps are held to the task record. `gh pr create` is refused while the
task folder has uncommitted changes or the branch isn't pushed, and
`gh pr merge` (or a local `git merge` of the task branch) is refused until the
record at the commit being merged says `phase: complete` with a gate-2 line.
So the record lands with the code, never in a follow-up PR. A merge in
GitHub's web UI, `git push origin flow/x:main`, `git pull origin flow/x`, or
a `## on` command that merges goes around it.

That reading is a heuristic. A path in a variable, a script, `xargs` or a build
tool can still change a file, and a command it can't parse is let through. The
gates stop the normal path and its common detours; they aren't a sandbox.

More detail: [docs/reference.md](docs/reference.md), and the reasoning behind
the design in [docs/design.md](docs/design.md).

## Development

```
python3 -m unittest discover tests -v      # hooks and scripts
claude plugin test .                       # the mod
claude plugin validate .                   # manifests and mod scan
python3 scripts/check_version_bump.py main # version is bumped
```

Every PR bumps the version (see [CLAUDE.md](CLAUDE.md)). The screenshots are
captured from a live session in a made-up repo by
[`scripts/demo/shoot.py`](scripts/demo/shoot.py), loading flow from your
checkout, so they can be retaken when the UI changes: `scripts/demo/shoot.py
--check`, then `scripts/demo/shoot.py`. CLAUDE.md says which image shows what.

## License

[Apache License 2.0](LICENSE). Fork it and change it as you like; keep the
[NOTICE](NOTICE) file with anything you redistribute.

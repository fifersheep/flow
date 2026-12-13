---
name: flow-retro
description: Workflow retro — reads the private feedback inbox that wind-down fills (one file per finished flow task) and turns problems that recur across tasks into general /flow start descriptions for improving Flow itself. Use for "/flow retro", "what does the flow feedback say", "review the workflow feedback". Not a flow phase (no branch, no workflow.md); writes nothing to any repo.
---

# Flow — retro

Each finished task leaves a feedback file on how Flow went (flow-wrap step
1b). One file is one data point. A retro looks across them and keeps only
what **recurs**, so Flow changes on evidence, not on one session's mood.
Not a phase: no branch, no worktree, no workflow.md.

## 1. Read

- The inbox is `$FLOW_FEEDBACK_DIR`, else `~/.local/share/flow/feedback/`.
  Read every `*.md` in it, and every earlier retro record in its `retros/`.
  An empty or missing inbox → say so and stop.
- One task can leave one file (`save` refuses a second), but dedupe on
  front-matter `project` + `task` anyway: a task counts once.

## 2. Group

- Group the items (Friction, Missing step, Worked, Idea) into **problems**:
  the same underlying gap, however each session worded it. Quote nothing yet.
- A problem **recurs** when two or more distinct tasks report it. List the
  rest as singletons, one line each — they wait for a second report.
- **Already actioned?** If an earlier retro record lists the problem as
  picked, show it only when a file NOT listed in that record reports it
  again, marked "reported again after <retro date>, flow <version>". Whether
  the fix held is the user's call: compare the file's `flow-version` with
  when the fix shipped. Never re-propose silently.
- "Worked" items that recur are worth naming too: they are what a change
  must not break.

## 3. Pick

Present the recurring problems: each with its count, the tasks' flow
versions, and the evidence in general terms. Ask the user which to act on
(AskUserQuestion, multiSelect, ≤4 per round, recommendation marked).

## 4. Describe

For each pick, write a ready-to-paste `/flow start <description>`:
the problem, the evidence count, what "fixed" would look like, and any
recurring "Worked" item it must not break.

**Scrub it.** Feedback files name private projects, but Flow's own repo may
be public, and the task that follows commits its record there. So the
description carries **no project names, ticket ids, people, PR numbers or
project file paths** — "a task's gate 2 needed a hands-on check of a
seeded build", not the ticket that did. Say so inside the description too:
**its record is public; cite inbox evidence in these same general terms.**

Print the descriptions in the chat. Run nothing, edit no skill: the change
goes through `/flow start` and its gate 1.

## 5. Record

Write `<inbox>/retros/<YYYY-MM-DD>.md` (a second retro the same day adds
`-2`, `-3`…; never overwrite an earlier record):
- the flow version the retro ran on;
- every problem found, recurring or singleton, with the inbox files it
  consumed;
- which were picked, and the description given for each.

The next retro reads it to avoid proposing the same problem twice. This is
the only file a retro writes, and it lives in the private inbox — never in
a repo.

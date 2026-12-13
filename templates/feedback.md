---
project: {{main checkout's folder name}}
task: {{task folder name}}
mode: {{full-or-lite}}
flow-version: {{plugin version this task ran on}}
date: {{YYYY-MM-DD}}
outcome: {{merged / merge deferred / abandoned}}, {{N gate-2 rounds}}
---
<!-- Workflow feedback: how FLOW went on this task, not how the product went.
     Saved by flow_feedback.py save to a private inbox outside every repo; never
     committed. /flow retro reads the inbox and turns problems that recur across
     tasks into Flow tasks.
     Every item cites its evidence: a [flow] line, a Deviation, a backward phase
     move, a gate round, a validator refusal or a commit. Mark anything you
     can't back up "(recollection)". Drop empty sections; an empty file is not
     written. -->

## Friction
- **{{what got in the way}}** — {{what happened}}. Evidence: {{pointer}}.

## Missing step
- **{{a step Flow should have had}}** — {{why}}. Evidence: {{pointer}}.

## Worked
- **{{a part of Flow that earned its keep}}** — {{what it caught or saved}}. Evidence: {{pointer}}.

## Idea
- **{{a change to try}}** — {{why}}.

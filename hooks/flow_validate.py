#!/usr/bin/env python3
"""flow_validate: PreToolUse gate for the flow plugin.

Exit 0 = allow. Exit 2 = block (reason on stderr). Any internal error → allow
(exit 0): a buggy validator must never wedge unrelated work.
"""
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from flow_common import (CHAINS, GATES, artifacts_dir, checkout_root,
                         find_project_root, parse_frontmatter)
from flow_record import problem as record_problem
from flow_shell import pr_actions, writes
LOCKED_PHASES = {"setup", "research", "planning", "plan-review", "reporting"}
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
ASSUMPTIONS_RE = re.compile(r"^##\s+Assumptions\b[^\n]*\n(.*?)(?=^##\s|\Z)",
                            re.MULTILINE | re.DOTALL)
REFUSAL_LOG_MAX = 1_000_000
# What the refusal is about, for the refusal log: the tool, and a path in the
# checkout the decision concerned. Set with plain assignments only; the log
# derives everything else lazily, inside block()'s swallow.
_CTX = {}


def simulate(tool_name, tool_input, current_text):
    if tool_name == "Write":
        return tool_input.get("content", "")
    old, new = tool_input.get("old_string", ""), tool_input.get("new_string", "")
    if tool_input.get("replace_all"):
        return current_text.replace(old, new)
    return current_text.replace(old, new, 1)


def main():
    payload = json.load(sys.stdin)
    _CTX["tool"] = payload.get("tool_name")
    if payload.get("tool_name") == "Bash":
        return check_shell(payload)
    if payload.get("tool_name") not in ("Write", "Edit"):
        return 0
    target = Path(payload["tool_input"]["file_path"]).resolve()
    _CTX["at"] = target
    root = find_project_root(payload).resolve()
    adir = (root / artifacts_dir(root)).resolve()
    if target.name == "workflow.md" and adir in target.parents:
        return check_state_machine(payload, target)
    return check_lockdown(target, root, adir)


def block(msg):
    try:
        log_refusal(msg)
    except Exception:
        pass  # the log is evidence for feedback, never a reason to allow
    print(f"flow: {msg}", file=sys.stderr)
    return 2


def log_refusal(msg):
    """Append one JSON line per refusal to ~/.cache/flow/refusals.jsonl, for
    the wind-down feedback step (flow_feedback.py evidence). Repo (the git
    common dir) and branch belong to the checkout the decision was about, so a
    refusal in a worktree is told apart from one in the main checkout. Runs
    only on a refusal: an allowed call costs no git call."""
    at = _CTX.get("at")
    root = checkout_root(at) if at is not None else None
    repo = branch = None
    if root is not None:
        r = subprocess.run(["git", "-C", str(root), "rev-parse",
                            "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True, timeout=5)
        repo = r.stdout.strip() or None if r.returncode == 0 else None
        branch = current_branch(root)
    log = Path(os.environ.get("HOME") or Path.home()) / ".cache" / "flow" / "refusals.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    if log.is_file() and log.stat().st_size > REFUSAL_LOG_MAX:
        os.replace(log, log.with_name(log.name + ".1"))
    line = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "repo": repo, "branch": branch, "tool": _CTX.get("tool"),
            "reason": msg}
    with log.open("a") as f:
        f.write(json.dumps(line) + "\n")


def effective_index(cur_phase, cur_mode, chain):
    """Index of cur_phase in the target chain; on a mode switch where
    cur_phase is absent, the index of its nearest predecessor (walking
    backward in the old chain) that the target chain shares."""
    if cur_phase in chain:
        return chain.index(cur_phase)
    old_chain = CHAINS.get(cur_mode, [])
    if cur_phase not in old_chain:
        return None  # unknown current phase; skip-guard cannot apply
    for p in reversed(old_chain[:old_chain.index(cur_phase)]):
        if p in chain:
            return chain.index(p)
    return None


def check_state_machine(payload, target):
    current_text = target.read_text() if target.is_file() else ""
    proposed_text = simulate(payload["tool_name"], payload["tool_input"],
                             current_text)
    cur, new = parse_frontmatter(current_text), parse_frontmatter(proposed_text)
    if cur.get("force") == "true" or new.get("force") == "true":
        return 0
    mode = new.get("mode", cur.get("mode", "full"))
    chain = CHAINS.get(mode)
    if chain is None:
        return block(f"unknown mode '{mode}' (expected full|lite)")
    new_phase = new.get("phase")
    if new_phase not in chain:
        return block(f"illegal phase '{new_phase}' for mode {mode}; "
                     f"legal: {', '.join(chain)}")
    if not current_text:
        if new_phase != "setup":
            return block("a new workflow.md must start at phase: setup")
        return 0
    cur_phase = cur.get("phase")
    cur_idx = effective_index(cur_phase, cur.get("mode", "full"), chain)
    if cur_idx is not None and chain.index(new_phase) > cur_idx + 1:
        return block(f"cannot skip from '{cur_phase}' to '{new_phase}' "
                     f"(next is '{chain[cur_idx + 1]}')")
    gate = GATES.get(new_phase)
    if gate and new_phase != cur_phase:
        entry = re.compile(r"^\s*-\s+\d{4}-\d{2}-\d{2}\s+.*" + re.escape(gate),
                           re.MULTILINE)
        if not entry.search(proposed_text):
            n = "1 (plan approval)" if gate == "gate 1:" else "2 (merge approval)"
            return block(f"entering '{new_phase}' requires a decision-log entry "
                         f"like '- YYYY-MM-DD {gate} ... approved by user' — "
                         f"gate {n} has not been recorded")
    if new_phase == "implementation" and new_phase != cur_phase:
        rc = check_plan_assumptions(target.parent)
        if rc:
            return rc
    return 0


def check_plan_assumptions(task_dir):
    """Gate 1 records that a plan was approved; this checks the plan admits
    what it guessed. plan.md must carry an Assumptions section with at least
    one real entry — commented examples and unfilled {{placeholders}} don't
    count. A plan with genuinely nothing to declare writes '- none — <reason>'
    and passes: the bar is an explicit statement, not a silent omission."""
    plan = task_dir / "plan.md"
    if not plan.is_file():
        return block(f"entering 'implementation' requires a plan at {plan} — "
                     f"gate 1 approves a plan, so one must exist")
    m = ASSUMPTIONS_RE.search(COMMENT_RE.sub("", plan.read_text()))
    entries = [ln for ln in (m.group(1).splitlines() if m else [])
               if ln.lstrip().startswith("-") and "{{" not in ln
               and ln.strip() != "-"]
    if not entries:
        return block(
            "entering 'implementation' requires an '## Assumptions & open "
            f"questions' section in {plan} carrying at least one entry — mark "
            "each [answered YYYY-MM-DD] / [assumed] / [open — owner], or write "
            "'- none — <reason>' if the plan truly made no judgment calls")
    return 0


def current_branch(root):
    # `branch --show-current` (not `rev-parse --abbrev-ref HEAD`): it works on
    # an unborn branch (fresh repo, no commits), where rev-parse exits 128.
    try:
        r = subprocess.run(["git", "-C", str(root), "branch", "--show-current"],
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip() or None if r.returncode == 0 else None
    except Exception:
        return None


def check_lockdown(target, root, adir):
    why = lock_reason(target, root, adir)
    return block(why) if why else 0


def lock_reason(target, root, adir):
    """Why a write to target is refused right now, or None: a task on the
    checkout's branch is before gate 1 (or at gate 2) and target isn't one of
    flow's own files — the task folder or .flow.md. A target outside root is
    never locked: root may be the CLAUDE_PROJECT_DIR fallback for a file in
    no checkout, such as /tmp."""
    if target != root and root not in target.parents:
        return None
    if not adir.is_dir():
        return None
    branch = current_branch(root)
    if branch is None:
        return None
    for wf_file in adir.glob("*/workflow.md"):
        fm = parse_frontmatter(wf_file.read_text())
        if (fm.get("branch") != branch or fm.get("force") == "true"
                or fm.get("phase") not in LOCKED_PHASES):
            continue
        task_dir = wf_file.parent.resolve()
        if (target == task_dir or task_dir in target.parents
                or target == (root / ".flow.md").resolve()):
            continue
        gate = "2 (merge approval)" if fm.get("phase") == "reporting" else "1 (plan approval)"
        return (f"task '{fm.get('task', task_dir.name)}' is in phase "
                f"'{fm.get('phase')}' — code edits are locked until gate "
                f"{gate} is recorded in {wf_file}")
    return None


def check_shell(payload):
    """The lockdown, for a Bash command: each file the command visibly writes
    (flow_shell reads it off the command) is held to the Write/Edit rule. Paths
    outside any checkout — /tmp, /dev/null — are never locked. Then the task
    record, at the PR steps that close a task (flow_record)."""
    cwd = (payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR")
           or os.getcwd())
    command = payload["tool_input"].get("command", "")
    for target, how in writes(command, cwd):
        _CTX["at"] = target
        root = checkout_root(target)
        if root is None:
            continue
        why = lock_reason(target, root, (root / artifacts_dir(root)).resolve())
        if why:
            return block(f"{why}; this command writes "
                         f"{target.relative_to(root)} (via {how})")
    for kind, ref, at, into in pr_actions(command, cwd):
        _CTX["at"] = at or cwd  # the checkout the PR step runs in
        why = record_problem(kind, ref, at, into)
        if why:
            return block(why)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)  # never wedge on validator bugs

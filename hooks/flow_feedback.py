#!/usr/bin/env python3
"""flow_feedback: the mechanical half of a task's workflow feedback.

At wind-down (flow-wrap step 1b) the model drafts a short file on how the
workflow went. The judgment is the model's; gathering the facts and saving the
file are done here, so they can be tested and can't be skipped:

    flow_feedback.py evidence --task <task dir>
        The task's [flow]-tagged lines, Deviations, gate lines, phase:
        transitions (backward moves marked, entries into reporting counted)
        and the validator refusals logged for its repo and branch since it was
        created. Transitions come from the history of the task's own branch
        when it still exists, else HEAD; after a squash merge or a deleted
        branch it says "history unavailable".

    flow_feedback.py save [--project P] --task SLUG [--replace]  < draft
        Writes the draft to <inbox>/<today>-<P>-<SLUG>.md and prints the path.
        <inbox> is $FLOW_FEEDBACK_DIR, else ~/.local/share/flow/feedback.

Feedback names the projects it came from, and a task record can be public, so
the inbox must sit outside every repo: `save` refuses (exit 2) an inbox inside
a git work tree, and a second file for the same task (a deferred merge
re-enters wind-down) unless --replace. --project defaults to the main
checkout's folder name — from a worktree too, where the worktree's own folder
is the task slug.

Exit 0 on success, 2 on a refusal, 1 on a usage error.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flow_common import CHAINS, checkout_root, parse_frontmatter  # noqa: E402

COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
# A [flow] tag sits right after the date; a line that merely mentions the tag
# (a question about it, a Progress item) isn't one.
FLOW_TAG_RE = re.compile(r"^\s*-\s+\d{4}-\d{2}-\d{2}\s+\[flow\].*$", re.MULTILINE)


def git(root, *args, env=None):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                       text=True, timeout=10, env=env)
    return r.stdout if r.returncode == 0 else None


def section(text, heading):
    m = re.search(rf"^##\s+{heading}\b[^\n]*\n(.*?)(?=^##\s|\Z)", text,
                  re.MULTILINE | re.DOTALL)
    body = COMMENT_RE.sub("", m.group(1)) if m else ""
    return [ln.rstrip() for ln in body.splitlines() if ln.lstrip().startswith("-")]


def common_dir(root):
    out = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(out.strip()).resolve() if out else None


def transitions(root, task_dir, fm):
    """The phases the record went through, oldest first, or None when the
    history holds at most one version of the file."""
    rel = task_dir.resolve().relative_to(root.resolve()) / "workflow.md"
    branch = fm.get("branch")
    ref = "HEAD"
    if branch and git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"):
        ref = branch
    shas = (git(root, "log", "--reverse", "--format=%H", ref, "--", str(rel)) or "").split()
    if len(shas) <= 1:
        return None
    phases = []
    for sha in shas:
        text = git(root, "show", f"{sha}:./{rel}")  # ./ = relative to root, not the top-level
        if text is not None:
            phases.append(parse_frontmatter(text).get("phase"))
    phases.append(fm.get("phase"))  # the working copy may be ahead
    seq = [p for i, p in enumerate(phases) if p and (i == 0 or p != phases[i - 1])]
    return seq


def evidence(task_dir):
    task_dir = Path(task_dir).resolve()
    wf = task_dir / "workflow.md"
    if not wf.is_file():
        print(f"flow_feedback: no workflow.md in {task_dir}", file=sys.stderr)
        return 1
    root = checkout_root(task_dir)
    text = wf.read_text()
    fm = parse_frontmatter(text)
    out = []

    def block(title, lines):
        out.append(f"## {title}")
        out.extend(lines or ["(none)"])
        out.append("")

    body = COMMENT_RE.sub("", text)
    block("[flow] lines", [m.group(0).strip() for m in FLOW_TAG_RE.finditer(body)])
    block("Deviations", section(text, "Deviations"))
    block("Gate lines", [m.group(0).strip() for m in
                         re.finditer(r"^\s*-\s+\d{4}-\d{2}-\d{2}\s+.*\bgate [12]:.*$",
                                     body, re.MULTILINE)])

    seq = transitions(root, task_dir, fm) if root else None
    if seq is None:
        block("Phase transitions", ["history unavailable (squash-merged, or the branch is gone)"])
    else:
        chain = CHAINS.get(fm.get("mode", "full"), CHAINS["full"])
        lines = []
        for a, b in zip(seq, seq[1:]):
            back = (a in chain and b in chain and chain.index(b) < chain.index(a))
            lines.append(f"- {a} → {b}" + ("  (backward)" if back else ""))
        lines.append(f"- entries into reporting: {sum(1 for p in seq[1:] if p == 'reporting')}")
        block("Phase transitions", lines)

    repo = common_dir(root) if root else None
    created = fm.get("created", "")
    hits = []
    logdir = Path(os.environ.get("HOME") or Path.home()) / ".cache" / "flow"
    for log in (logdir / "refusals.jsonl.1", logdir / "refusals.jsonl"):
        if not log.is_file():
            continue
        for raw in log.read_text().splitlines():
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            if (repo and e.get("repo") and Path(e["repo"]).resolve() == repo
                    and e.get("branch") == fm.get("branch")
                    and local_date(e.get("ts")) >= created):
                hits.append(f"- {e.get('ts')} {e.get('tool')}: {e.get('reason')}")
    block("Validator refusals", hits)
    print("\n".join(out).rstrip())
    return 0


def local_date(ts):
    """The log's UTC timestamp as a local date, to compare with `created`
    (written in the user's local date)."""
    try:
        return datetime.datetime.fromisoformat(str(ts)).astimezone().date().isoformat()
    except ValueError:
        return str(ts)[:10]


def inbox():
    d = os.environ.get("FLOW_FEEDBACK_DIR")
    if d:
        return Path(d).expanduser()
    return Path(os.environ.get("HOME") or Path.home()) / ".local" / "share" / "flow" / "feedback"


def inside_work_tree(path):
    """True when path (or, if it doesn't exist yet, its nearest existing
    ancestor) is inside a git work tree. Fails closed: only git's plain
    "not a git repository" answer counts as outside. Every GIT_* variable is
    cleared, so GIT_DIR, GIT_WORK_TREE or GIT_CEILING_DIRECTORIES can't hide a
    repo."""
    anc = path.resolve()
    while not anc.exists():
        anc = anc.parent
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        r = subprocess.run(["git", "-C", str(anc), "rev-parse", "--is-inside-work-tree"],
                           capture_output=True, text=True, timeout=10, env=env)
    except Exception:
        return True
    if r.returncode == 0:
        return r.stdout.strip() != "false"
    return "not a git repository" not in r.stderr


def default_project():
    repo = common_dir(Path.cwd())
    if repo is None:
        return None
    return (repo.parent if repo.name == ".git" else repo).name


def save(project, task, replace):
    draft = sys.stdin.read()
    if not draft.strip():
        print("flow_feedback: nothing to save (empty draft)", file=sys.stderr)
        return 2
    project = project or default_project()
    if not project:
        print("flow_feedback: not in a git checkout; pass --project", file=sys.stderr)
        return 1
    box = inbox()
    if inside_work_tree(box):
        print(f"flow_feedback: refusing {box}: it is inside a git work tree, and "
              "feedback names private projects. Set FLOW_FEEDBACK_DIR to a "
              "folder outside every repo.", file=sys.stderr)
        return 2
    name = f"{project}-{task}.md"
    existing = sorted(p for p in box.glob(f"*-{name}")
                      if re.fullmatch(r"\d{4}-\d{2}-\d{2}-" + re.escape(name), p.name)
                      ) if box.is_dir() else []
    if existing and not replace:
        print(f"flow_feedback: feedback for {project}/{task} already exists: "
              f"{existing[-1]} (pass --replace to overwrite)", file=sys.stderr)
        return 2
    box.mkdir(parents=True, exist_ok=True)
    for old in existing:
        old.unlink()
    path = box / f"{datetime.date.today().isoformat()}-{project}-{task}.md"
    path.write_text(draft if draft.endswith("\n") else draft + "\n")
    print(path)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="flow_feedback.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ev = sub.add_parser("evidence")
    ev.add_argument("--task", required=True)
    sv = sub.add_parser("save")
    sv.add_argument("--project")
    sv.add_argument("--task", required=True)
    sv.add_argument("--replace", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 1 if e.code else 0
    if a.cmd == "evidence":
        return evidence(a.task)
    return save(a.project, a.task, a.replace)


if __name__ == "__main__":
    sys.exit(main())

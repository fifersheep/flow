"""flow_record: the task record at the PR steps that close a task.

`gh pr create` needs the task's folder committed and its branch pushed, so the
PR carries the record. `gh pr merge` and a local `git merge <ref>` need the
record at the commit being merged to say `phase: complete` with a gate-2 line
in its decision log, so the record lands with the code, never in a follow-up.

Each check returns why it refuses, or None. A branch no task claims isn't
flow's, and passes. Anything this can't find out (no gh, no network, a git
error) is None too: like the rest of the validator, a failure of its own lets
the command through.
"""
import json
import re
import subprocess
from pathlib import Path

from flow_common import artifacts_dir, checkout_root, parse_frontmatter
from flow_status import worktrees

GATE2_RE = re.compile(r"^\s*-\s+\d{4}-\d{2}-\d{2}\s+.*gate 2:", re.MULTILINE)
GH_TIMEOUT = 20


def run(argv, cwd, timeout=10):
    try:
        return subprocess.run(argv, cwd=str(cwd), capture_output=True,
                              text=True, timeout=timeout)
    except Exception:
        return None


def git(root, *args):
    r = run(["git", "-C", str(root), *args], root)
    return r.stdout if r is not None and r.returncode == 0 else None


def problem(kind, ref, cwd, into=None):
    """Why the PR step pr_actions read is refused, or None. into: the branch
    the command switches to before a git merge, else the one checked out."""
    root = checkout_root(cwd)
    if root is None:
        return None
    if kind == "create":
        return create_problem(root, ref)
    if kind == "merge":
        return merge_problem(root, ref)
    if kind == "git-merge":
        return git_merge_problem(root, ref, into)
    return None


def claims(root, branch):
    """[(checkout, workflow.md, frontmatter)] for every local copy of a task
    on branch, across the repo's checkouts; the one with branch checked out
    first."""
    found = []
    for wt, wt_branch in worktrees(root):
        adir = wt / artifacts_dir(wt)
        for wf in sorted(adir.glob("*/workflow.md")):
            try:
                fm = parse_frontmatter(wf.read_text())
            except OSError:
                continue
            if fm.get("branch") == branch:
                found.append((wt_branch == branch, wt, wf, fm))
    found.sort(key=lambda c: not c[0])
    return [c[1:] for c in found], any(c[0] for c in found)


def forced(copies):
    return any(fm.get("force") == "true" for _, _, fm in copies)


def create_problem(root, head):
    branch = head or (git(root, "branch", "--show-current") or "").strip()
    if not branch:
        return None
    copies, checked_out = claims(root, branch)
    if not checked_out or forced(copies):
        return None
    wt, wf, fm = copies[0]
    task, folder = fm.get("task") or wf.parent.name, wf.parent.relative_to(wt)
    dirty = git(wt, "status", "--porcelain", "--", str(wf.parent))
    if dirty is None:
        return None
    if dirty.strip():
        return (f"task '{task}' has uncommitted changes in {folder} — commit "
                f"the task folder before opening its PR, so the PR carries "
                f"the record:\n{dirty.rstrip()}")
    if git(wt, "rev-parse", "--verify", "-q", f"{branch}@{{u}}") is None:
        return (f"branch {branch} isn't pushed — push it "
                f"(git push -u origin {branch}) before opening its PR")
    ahead = git(wt, "rev-list", "--count", f"{branch}@{{u}}..{branch}")
    if ahead and ahead.strip() != "0":
        return (f"branch {branch} is {ahead.strip()} commit(s) ahead of its "
                f"upstream — push it (git push -u origin {branch}) before "
                f"opening its PR")
    return None


def merge_problem(root, selector):
    argv = ["gh", "pr", "view", *([selector] if selector else []),
            "--json", "headRefName,headRefOid"]
    r = run(argv, root, timeout=GH_TIMEOUT)
    if r is None or r.returncode != 0:
        return None
    try:
        pr = json.loads(r.stdout)
        branch, oid = pr["headRefName"], pr["headRefOid"]
    except (ValueError, KeyError, TypeError):
        return None
    return record_problem(root, oid, branch, f"the PR's head ({branch})")


def git_merge_problem(root, ref, into=None):
    oid = (git(root, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}") or "").strip()
    if not oid:
        return None  # git merge will say so itself
    into = into or (git(root, "branch", "--show-current") or "").strip()
    if into and claims(root, into)[0]:
        return None  # into a task's own branch: catching up, or stacking
    names = [ref.removeprefix("refs/heads/")]
    remotes = (git(root, "remote") or "").split()
    first, _, rest = names[0].partition("/")
    if rest and first in remotes:
        names.append(rest)
    for branch in names:
        why = record_problem(root, oid, branch, ref)
        if why:
            return why
    return None


def record_problem(root, oid, branch, what):
    copies, _ = claims(root, branch)
    if forced(copies):
        return None
    if git(root, "cat-file", "-e", f"{oid}^{{commit}}") is None:
        return (f"the commit being merged ({oid[:7]}) isn't in this clone, so "
                f"flow can't read its task record — fetch (or push) and merge "
                f"again") if copies else None
    record = record_at(root, oid, branch)
    if record is None:
        if not copies:
            return None  # no task claims this branch: not flow's
        _, wf, fm = copies[0]
        return (f"task '{fm.get('task') or wf.parent.name}' isn't in the "
                f"commit being merged ({oid[:7]}): its folder was never "
                f"committed — commit the task folder, push, and merge again")
    path, text = record
    fm = parse_frontmatter(text)
    if fm.get("force") == "true":
        return None
    task = fm.get("task") or Path(path).parent.name
    if fm.get("phase") != "complete":
        return (f"the task record at {what} says task '{task}' is in phase "
                f"'{fm.get('phase')}' — finish wind-down first: set phase: "
                f"complete, commit the task folder, push, then merge")
    if not GATE2_RE.search(text):
        return (f"the task record at {what} has no gate 2 entry for task "
                f"'{task}' — a merge needs '- YYYY-MM-DD gate 2: merge "
                f"approved by user' in its decision log")
    return None


def record_at(root, oid, branch):
    """(path, text) of the workflow.md at commit oid whose branch: is branch,
    or None. One git grep finds the candidates; the frontmatter decides."""
    adir = artifacts_dir(root)
    r = run(["git", "-C", str(root), "grep", "-l", "-F", "-e",
             f"branch: {branch}", oid, "--", f"{adir}/*/workflow.md"], root)
    if r is None or r.returncode not in (0, 1):
        return None
    for line in r.stdout.splitlines():
        path = line.split(":", 1)[1] if line.startswith(oid) else line
        text = git(root, "show", f"{oid}:{path}")
        if text is not None and parse_frontmatter(text).get("branch") == branch:
            return path, text
    return None

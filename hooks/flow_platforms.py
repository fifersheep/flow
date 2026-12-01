#!/usr/bin/env python3
"""flow_platforms: which checks to run for a task in a monorepo.

A repo with several platforms (android, ios, web…) declares them in .flow.md:

    verify: npm run lint                 # cross-cutting; always runs
    ## platforms
    - android
      - paths: android/
      - setup: cd android && ./gradlew dependencies
      - verify: cd android && ./gradlew test
    - web
      - paths: web/, packages/ui/
      - verify: npm --prefix web test
    - ignore
      - paths: docs/, README.md

The skills decide which platforms a task is for (the ticket, the description,
the user), which is judgment. Turning that and the diff into commands is
mechanical, so it is done here:

    flow_platforms.py commands <setup|verify|verify-app>
        [--root DIR] [--platforms a,b|all] [--base REF]

It prints, one per line:

    scope: <platforms> (<why>)
    added: <platform> (diff <path>)        a platform the diff pulled in
    missing <kind>: <platforms>             in scope, but nothing to run for it
    run: <command>                          the top-level command, first
    run [<platform>]: <command>             then each platform's, config order
    none: no <kind> command configured      instead of run lines, if none

With --base, every file changed since the merge base with REF (committed,
uncommitted, untracked; both sides of a rename) widens the scope to its
platform, and a file no platform or `ignore` claims widens it to all. The
artifacts dir and the worktrees dir never widen anything.

Exits 2 on a malformed section, an unknown platform or a git failure: a
narrower scope than the diff deserves must never pass silently.
"""
import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

from flow_common import artifacts_dir, checkout_root

KINDS = ("setup", "verify", "verify-app")
PLATFORM_KEYS = ("paths",) + KINDS
IGNORE = "ignore"

COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
SECTION_RE = re.compile(r"^##\s+platforms\b[^\n]*\n(.*?)(?=^##\s|\Z)",
                        re.MULTILINE | re.DOTALL | re.IGNORECASE)
NAME_RE = re.compile(r"^-\s*([A-Za-z0-9_.-]+)\s*$")
ENTRY_RE = re.compile(r"^\s+-\s*([A-Za-z-]+)\s*:\s*(.*?)\s*$")


class ConfigError(Exception):
    """A config or git problem that must stop the run (exit 2)."""


def _is_placeholder(v):
    """An unfilled template value: the whole of it is one {{…}}. Braces inside
    a real command (docker -f '{{.Id}}') are not a placeholder."""
    v = v.strip()
    return v.startswith("{{") and v.endswith("}}")


def _value(v):
    """A config value, or None if blank or an unfilled {{placeholder}}."""
    v = (v or "").strip()
    return None if not v or _is_placeholder(v) else v


def _split_paths(v):
    return [p.strip() for p in v.split(",") if p.strip()]


def parse_config(text):
    """(top, platforms, ignore) from .flow.md text.

    top: {kind: command} from the top-level keys (before the first ## heading).
    platforms: {name: {"paths": [...], kind: command}} in config order.
    ignore: paths the reserved `ignore` entry claims."""
    text = COMMENT_RE.sub("", text)
    preamble = re.split(r"^##\s", text, maxsplit=1, flags=re.MULTILINE)[0]
    top = {}
    for kind in KINDS:
        m = re.search(rf"^{re.escape(kind)}:[ \t]*(.*)$", preamble, re.MULTILINE)
        if m and _value(m.group(1)):
            top[kind] = _value(m.group(1))

    m = SECTION_RE.search(text)
    if not m:
        return top, {}, []
    platforms, ignore, current = {}, None, None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        if _is_placeholder(line.strip().lstrip("-").strip()):
            # skipping it would hang its key lines on the platform above
            raise ConfigError(f"## platforms: unfilled placeholder "
                              f"'{line.strip()}' — fill it in or remove it")
        name = NAME_RE.match(line)
        if name:
            current = name.group(1).lower()
            if current in platforms or (current == IGNORE and ignore is not None):
                raise ConfigError(f"platform '{current}' is declared twice")
            if current == IGNORE:
                ignore = []
            else:
                platforms[current] = {}
            continue
        entry = ENTRY_RE.match(line)
        if not entry or current is None:
            raise ConfigError(
                f"## platforms: can't read line '{line.strip().lstrip('- ')}' — "
                f"expected '- <platform>' then indented '- <key>: <value>' lines")
        key, value = entry.group(1).lower(), _value(entry.group(2))
        if current == IGNORE:
            if key != "paths":
                raise ConfigError(f"'ignore' takes only paths, not '{key}'")
            ignore.extend(_split_paths(value or ""))
            continue
        if key not in PLATFORM_KEYS:
            raise ConfigError(f"platform '{current}': unknown key '{key}' "
                              f"(expected {', '.join(PLATFORM_KEYS)})")
        if key in platforms[current]:
            raise ConfigError(f"platform '{current}': '{key}' given twice")
        if value is None:
            continue
        platforms[current][key] = _split_paths(value) if key == "paths" else value
    for name, spec in platforms.items():
        if not spec.get("paths"):
            raise ConfigError(f"platform '{name}' has no paths")
    return top, platforms, ignore or []


def matches(path, pattern):
    """A glob if the pattern has glob characters, else a path prefix: `ios/`
    and `ios` both claim ios/App.swift, neither claims iosx/."""
    if any(c in pattern for c in "*?["):
        return fnmatch.fnmatchcase(path, pattern)
    pattern = pattern.rstrip("/")
    return path == pattern or path.startswith(pattern + "/")


def _git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args],
                       capture_output=True, text=True)
    if r.returncode:
        raise ConfigError(f"git {' '.join(args)} failed: "
                          f"{(r.stderr or r.stdout).strip()}")
    return r.stdout


def changed_files(root, base):
    """Files changed since the merge base with base: committed, staged,
    unstaged and untracked, with both sides of every rename."""
    mb = _git(root, "merge-base", base, "HEAD").strip()
    if not mb:
        raise ConfigError(f"git merge-base {base} HEAD found no common ancestor")
    # -z: raw paths, never C-quoted (a quoted path would match nothing)
    tracked = _git(root, "diff", "--name-only", "--no-renames", "-z", mb).split("\0")
    untracked = _git(root, "ls-files", "-z", "--others", "--exclude-standard").split("\0")
    return [p for p in dict.fromkeys(tracked + untracked) if p]


def _excluded_dirs(root, text):
    """Flow's own dirs: task folders and worktrees never widen the scope."""
    out = [artifacts_dir(root)]
    m = re.search(r"^worktrees:[ \t]*(\S+)", text, re.MULTILINE)
    if m and _value(m.group(1)):
        base = m.group(1).split("<", 1)[0]
        base = base.rsplit("/", 1)[0] if "<" in m.group(1) else base
        if base and not base.startswith(("/", "..", "~")):
            out.append(base)
    out = [re.sub(r"^(\./)+", "", d).strip("/") for d in out]
    return [d for d in out if d]


def resolve(root, kind, platforms_arg=None, base=None):
    """The output lines for `commands <kind>`. Raises ConfigError."""
    root = Path(root)
    cfg = root / ".flow.md"
    text = cfg.read_text() if cfg.is_file() else ""
    top, platforms, ignore = parse_config(text)
    names = list(platforms)

    requested = [p.strip().lower() for p in (platforms_arg or "").split(",") if p.strip()]
    if requested and requested != ["all"]:
        for p in requested:
            if p not in platforms:
                raise ConfigError(f"unknown platform '{p}' "
                                  f"(configured: {', '.join(names) or 'none'})")

    out, added = [], {}
    if not platforms:
        scope, why = [], None
        out.append("scope: none (no platforms configured)")
    elif not requested or requested == ["all"]:
        scope = names
        why = "all: declared" if requested else "all: no --platforms given"
    else:
        scope = [n for n in names if n in requested]
        why = None
        if base:
            excluded = _excluded_dirs(root, text)
            for path in changed_files(root, base):
                if any(matches(path, d) for d in excluded):
                    continue
                hit = [n for n in names if any(matches(path, p) for p in platforms[n]["paths"])]
                if not hit:
                    if any(matches(path, p) for p in ignore):
                        continue
                    for n in names:
                        if n not in scope and n not in added:
                            added[n] = f"diff {path}, unmapped"
                    continue
                for n in hit:
                    if n not in scope and n not in added:
                        added[n] = f"diff {path}"
        if added:
            why = f"declared: {', '.join(scope)}; widened by diff"
            scope = [n for n in names if n in scope or n in added]
        else:
            why = "declared"

    if platforms:
        out.append(f"scope: {', '.join(scope)} ({why})")
    out += [f"added: {n} ({added[n]})" for n in names if n in added]
    missing = [n for n in scope if kind not in platforms[n]]
    if missing:
        out.append(f"missing {kind}: {', '.join(missing)}")
    runs = [f"run: {top[kind]}"] if kind in top else []
    runs += [f"run [{n}]: {platforms[n][kind]}" for n in scope if kind in platforms[n]]
    out += runs or [f"none: no {kind} command configured"]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="flow_platforms.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("commands", help="the checks to run for a task")
    c.add_argument("kind", choices=KINDS)
    c.add_argument("--root", help="checkout root (default: the cwd's)")
    c.add_argument("--platforms", help="comma-separated, or 'all' (default: all)")
    c.add_argument("--base", help="widen by the diff since the merge base with this ref")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    root = Path(args.root) if args.root else (checkout_root(Path.cwd()) or Path.cwd())
    try:
        lines = resolve(root, args.kind, args.platforms, args.base)
    except ConfigError as e:
        print(f"flow_platforms: {e}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())

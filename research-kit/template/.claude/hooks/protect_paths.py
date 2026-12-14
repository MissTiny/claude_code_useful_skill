#!/usr/bin/env python3
"""Directory protection for research projects (Claude Code PreToolUse hook).

Three tiers; paths are relative to the project root (the git root, worktree-aware):
  DENY  - blocked outright; Claude cannot modify
  ASK   - always prompts you; proceeds only if you approve (even with auto-accept edits on)
  other - not intercepted; governed by CLAUDE.md

What is checked:
  - Target files of Edit / Write / MultiEdit / NotebookEdit
  - Obvious writes in Bash commands (redirection >, rm, mv, cp target, sed -i, tee, touch, ...)
  - git commands in Bash that change the staging area or commits (staging area = what you accepted)
  - Package install/uninstall commands in Bash

Note: Bash detection is heuristic and cannot see files written inside Python scripts.
The real backstop for data/ is OS-level read-only permission: chmod -R a-w data/
"""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

# ======== edit per project ========
DENY = ["data/"]
ASK = [
    "src/",
    "tests/",
    "spec/",
    "configs/",
    "requirements.txt",
    "requirements-lock.txt",
    "environment.yml",
    "environment.yaml",
    "CLAUDE.md",
    ".claude/",
]
# git subcommands that change the staging area, commits, or working tree -> ask
GIT_ASK_SUBCMDS = {
    "add", "commit", "reset", "restore", "checkout", "switch", "stash",
    "clean", "rm", "mv", "rebase", "merge", "cherry-pick", "revert",
    "apply", "am", "push", "update-ref", "worktree",
}
# ==============================

PKG_RE = re.compile(
    r"\b(pip3?|conda|mamba|micromamba|uv)\s+(install|uninstall|remove|update|upgrade|add|sync)\b"
    r"|\bpython3?\s+-m\s+pip\s+(install|uninstall)\b"
)
REDIRECT_RE = re.compile(r"(?:^|[^0-9&<>])(?:[0-9]?>>?|&>>?)\s*([^\s;&|<>]+)")
SEGMENT_SPLIT_RE = re.compile(r"\|\||&&|;|\||\n")

ALL_ARGS_CMDS = {"rm", "rmdir", "unlink", "touch", "chmod", "chown", "truncate", "shred", "mv", "tee", "mkdir"}
LAST_ARG_CMDS = {"cp", "rsync", "ln", "install"}


def emit(decision, reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    }, ensure_ascii=False))
    sys.exit(0)


def git_root(start: Path):
    d = start
    while not d.exists() and d != d.parent:
        d = d.parent
    if d.is_file():
        d = d.parent
    try:
        out = subprocess.run(["git", "-C", str(d), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, timeout=5)
        if out.returncode == 0 and out.stdout.strip():
            return Path(os.path.realpath(out.stdout.strip()))
    except Exception:
        pass
    return None


def fallback_root():
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(os.path.realpath(env))
    return Path(os.path.realpath(Path(__file__).resolve().parents[2]))


def tier_of(path_str, cwd):
    """Return ('deny'|'ask'|None, relative path)"""
    p = Path(os.path.expanduser(path_str))
    if not p.is_absolute():
        p = Path(cwd) / p
    p = Path(os.path.realpath(p))
    root = git_root(p.parent) or fallback_root()
    try:
        rel = p.relative_to(root).as_posix()
    except ValueError:
        return None, str(p)
    low = rel.lower()

    def match(prefixes):
        for pre in prefixes:
            pl = pre.lower()
            if pl.endswith("/"):
                if low == pl[:-1] or low.startswith(pl):
                    return True
            elif low == pl:
                return True
        return False

    if match(DENY):
        return "deny", rel
    if match(ASK):
        return "ask", rel
    return None, rel


def split_tokens(seg):
    try:
        toks = shlex.split(seg)
    except ValueError:
        toks = seg.split()
    while toks and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[0]) or toks[0] in ("sudo", "command", "env", "nohup", "time")):
        toks = toks[1:]
    return toks


def bash_targets(cmd):
    """Find paths a command may write to or delete"""
    targets = []
    for seg in SEGMENT_SPLIT_RE.split(cmd):
        seg = seg.strip()
        if not seg:
            continue
        for t in REDIRECT_RE.findall(seg):
            if t.startswith("&") or t == "/dev/null":
                continue
            targets.append(t)
        toks = split_tokens(seg)
        if not toks:
            continue
        name = os.path.basename(toks[0])
        args = [t for t in toks[1:] if not t.startswith("-")]
        if name in ALL_ARGS_CMDS:
            targets += args
        elif name in LAST_ARG_CMDS and args:
            targets.append(args[-1])
        elif name in ("sed", "perl") and any(t.startswith("-i") or t == "--in-place" or (name == "perl" and re.match(r"^-[a-zA-Z]*i", t)) for t in toks[1:]):
            targets += args
        elif name == "dd":
            targets += [t[3:] for t in toks[1:] if t.startswith("of=")]
        elif name in ("unzip",) and "-d" in toks:
            i = toks.index("-d")
            if i + 1 < len(toks):
                targets.append(toks[i + 1])
        elif name == "tar" and "-C" in toks:
            i = toks.index("-C")
            if i + 1 < len(toks):
                targets.append(toks[i + 1])
    return targets


def git_subcommands(cmd):
    found = []
    for seg in SEGMENT_SPLIT_RE.split(cmd):
        toks = split_tokens(seg.strip())
        if not toks or os.path.basename(toks[0]) != "git":
            continue
        i = 1
        while i < len(toks) and toks[i].startswith("-"):
            i += 2 if toks[i] in ("-C", "-c", "--git-dir", "--work-tree") else 1
        if i < len(toks) and toks[i] in GIT_ASK_SUBCMDS:
            found.append(toks[i])
    return found


def main():
    data = json.load(sys.stdin)
    tool = data.get("tool_name", "")
    tin = data.get("tool_input", {}) or {}
    cwd = data.get("cwd") or os.getcwd()

    decisions = []  # (decision, reason)

    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = tin.get("file_path") or tin.get("notebook_path")
        if path:
            t, rel = tier_of(path, cwd)
            if t == "deny":
                decisions.append(("deny", f"{rel} is in a protected directory (modification denied). Raw data is read-only; see CLAUDE.md rule 5."))
            elif t == "ask":
                decisions.append(("ask", f"{rel} is in a directory that needs your approval. Check: is this change in the approved change proposal?"))

    elif tool == "Bash":
        cmd = tin.get("command", "")
        for target in bash_targets(cmd):
            t, rel = tier_of(target, cwd)
            if t == "deny":
                decisions.append(("deny", f"The command would write to or delete protected path {rel} (denied)."))
            elif t == "ask":
                decisions.append(("ask", f"The command would write to or delete {rel}; needs your approval."))
        subs = git_subcommands(cmd)
        if subs:
            decisions.append(("ask", f"git {'/'.join(sorted(set(subs)))} changes the staging area, commits, or working tree. The staging area holds what you reviewed and accepted; needs your approval."))
        if PKG_RE.search(cmd):
            decisions.append(("ask", "The command would install/uninstall/upgrade dependencies, which is not allowed without permission (CLAUDE.md rule 5); needs your approval."))

    if not decisions:
        sys.exit(0)  # no decision; normal permission flow applies
    for want in ("deny", "ask"):
        reasons = [r for d, r in decisions if d == want]
        if reasons:
            emit(want, " ".join(dict.fromkeys(reasons)))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # if this script itself fails, ask rather than allow
        emit("ask", f"The directory protection script failed ({type(e).__name__}: {e}); please confirm this action manually.")

#!/usr/bin/env python3
"""Record every reviewed change: patch + snapshot + log entry. No commit required.

How it works: the staging area = what the user reviewed and accepted.
  start        before a change, remember the staging area (as a tree) and HEAD
  finish       after the user reviews in VS Code (accept = stage, reject = revert),
               save the difference between "staging area at start" and "staging area now" as a patch,
               create a hidden snapshot refs/research/<id> (branches, index, and working tree untouched),
               and append a log entry skeleton to logs/YYYY-MM-DD.md for Claude to fill in
  link-commit  after the user commits, link "not committed" entries to the current commit
  status / abort

Usage:
  python change.py start --title "Implement KL term (spec S3)"
  python change.py finish
  python change.py link-commit
  python change.py status
  python change.py abort
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

EXCLUDE_FROM_REVIEW_CHECK = ("logs/", "results/")
NOT_COMMITTED = "- Commit: not committed"


def git(*args, check=True, env=None):
    r = subprocess.run(["git", *args], capture_output=True, text=True, env=env)
    if check and r.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout.rstrip("\n")


def repo_root():
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("Not inside a git repository. Run git init first.")
    return Path(r.stdout.strip())


ROOT = repo_root()
LOGS = ROOT / "logs"
PATCHES = LOGS / "patches"
PENDING = LOGS / ".pending.json"


def now():
    return dt.datetime.now().astimezone()


def head_or_none():
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def unreviewed_files():
    """Working-tree changes that are neither staged nor reverted (excluding logs/ and results/)."""
    changed = git("-C", str(ROOT), "diff", "--name-only").splitlines()
    untracked = git("-C", str(ROOT), "ls-files", "--others", "--exclude-standard").splitlines()
    files = [f for f in changed + untracked if f and not f.startswith(EXCLUDE_FROM_REVIEW_CHECK)]
    return sorted(set(files))


def next_id(today):
    PATCHES.mkdir(parents=True, exist_ok=True)
    nums = []
    for p in PATCHES.glob(f"{today}_*.patch"):
        try:
            nums.append(int(p.stem.split("_")[1]))
        except (IndexError, ValueError):
            pass
    log = LOGS / f"{today}.md"
    for line in log.read_text(encoding="utf-8").splitlines() if log.exists() else []:
        if line.startswith(f"## [{today}_"):
            try:
                nums.append(int(line.split("_")[1].split("]")[0]))
            except (IndexError, ValueError):
                pass
    return f"{today}_{(max(nums) + 1 if nums else 1):03d}"


def cmd_start(a):
    if PENDING.exists():
        p = json.loads(PENDING.read_text(encoding="utf-8"))
        sys.exit(f"Change [{p['id']}] {p['title']} is still in progress. Run finish or abort first.")
    leftovers = unreviewed_files()
    if leftovers and not a.force:
        print("⚠ The working tree already has unreviewed (unstaged) changes; they would be mixed into this review:")
        for f in leftovers:
            print(f"   {f}")
        print("Ask the user to handle them first (stage or revert), or add --force with the user's agreement.")
        sys.exit(1)
    today = now().strftime("%Y-%m-%d")
    cid = next_id(today)
    state = {
        "id": cid,
        "title": a.title,
        "started": now().isoformat(timespec="seconds"),
        "base_head": head_or_none(),
        "index_tree": git("-C", str(ROOT), "write-tree"),
    }
    LOGS.mkdir(parents=True, exist_ok=True)
    PENDING.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Started change [{cid}] {a.title}")
    print(f"Base HEAD: {(state['base_head'] or '(no commits yet)')[:10]}")


def cmd_finish(a):
    if not PENDING.exists():
        sys.exit("No change in progress (run start first).")
    st = json.loads(PENDING.read_text(encoding="utf-8"))
    leftovers = unreviewed_files()
    if leftovers and not a.allow_unreviewed:
        print("⚠ These files still have unreviewed changes (neither staged nor reverted):")
        for f in leftovers:
            print(f"   {f}")
        print("Ask the user to finish the review in VS Code; if these are unrelated to this change, add --allow-unreviewed after the user confirms.")
        sys.exit(1)

    t0 = st["index_tree"]
    t1 = git("-C", str(ROOT), "write-tree")
    cid, title = st["id"], st["title"]
    finished = now().isoformat(timespec="seconds")
    patch_rel = snapshot = None
    name_status = []

    if t0 != t1:
        diff = git("-C", str(ROOT), "diff", "--binary", t0, t1)
        name_status = git("-C", str(ROOT), "diff", "--name-status", t0, t1).splitlines()
        stat = git("-C", str(ROOT), "diff", "--stat", t0, t1)
        PATCHES.mkdir(parents=True, exist_ok=True)
        patch_path = PATCHES / f"{cid}.patch"
        header = (f"# Change [{cid}] {title}\n# Started {st['started']}  Reviewed {finished}\n"
                  f"# Base HEAD {st['base_head'] or 'none'}\n# Apply with: git apply {patch_path.relative_to(ROOT).as_posix()}\n#\n"
                  + "".join(f"# {l}\n" for l in stat.splitlines()) + "\n")
        patch_path.write_text(header + diff + "\n", encoding="utf-8")
        patch_rel = patch_path.relative_to(ROOT).as_posix()
        # Hidden snapshot: a commit object on no branch, holding the full reviewed staging area
        parent = ["-p", st["base_head"]] if st["base_head"] else []
        env = dict(os.environ)
        if not git("-C", str(ROOT), "config", "user.name", check=False):
            env.setdefault("GIT_AUTHOR_NAME", "research-log")
            env.setdefault("GIT_COMMITTER_NAME", "research-log")
        if not git("-C", str(ROOT), "config", "user.email", check=False):
            env.setdefault("GIT_AUTHOR_EMAIL", "research-log@localhost")
            env.setdefault("GIT_COMMITTER_EMAIL", "research-log@localhost")
        snap = git("-C", str(ROOT), "commit-tree", t1, *parent, "-m", f"[research {cid}] {title}", env=env)
        git("-C", str(ROOT), "update-ref", f"refs/research/{cid}", snap)
        snapshot = f"refs/research/{cid}"

    files_md = "\n".join(f"  - `{l}`" for l in name_status) if name_status else "  - (none: every hunk was rejected, or nothing changed)"
    snap_md = (f"`{snapshot}` (inspect: git show {snapshot} --stat; restore: git checkout {snapshot})"
               if snapshot else "none")
    entry = f"""
## [{cid}] {title}
- Time: started {st['started']}; reviewed {finished}
- Base HEAD: {(st['base_head'] or 'no commits yet')[:10]}
- Patch: {f'`{patch_rel}`' if patch_rel else 'none'}
- Snapshot: {snap_md}
{NOT_COMMITTED}
- Files changed:
{files_md}
- What changed: <<TODO>>
- Why: <<TODO>>
- Spec / paper equation: <<TODO>>
- Verification: <<TODO: command + excerpt of actual output>>
- Rejected hunks: <<TODO: "none" if none>>
- Uncertainties / open issues: <<TODO: "none" if none>>
"""
    log = LOGS / f"{finished[:10]}.md"
    if not log.exists():
        log.write_text(f"# Change log {finished[:10]}\n", encoding="utf-8")
    with log.open("a", encoding="utf-8") as f:
        f.write(entry)
    PENDING.unlink()
    print(f"Recorded [{cid}] → {log.relative_to(ROOT).as_posix()}")
    print(f"Patch: {patch_rel or 'none (no accepted changes)'}")
    print("Next: fill in every <<TODO>> in the log entry.")


def cmd_link_commit(a):
    head = head_or_none()
    if not head:
        sys.exit("No commits yet.")
    short = head[:10]
    n = 0
    for log in sorted(LOGS.glob("*.md")):
        text = log.read_text(encoding="utf-8")
        new = text.replace(NOT_COMMITTED, f"- Commit: `{short}` (linked {now().strftime('%Y-%m-%d %H:%M')})")
        if new != text:
            n += text.count(NOT_COMMITTED)
            log.write_text(new, encoding="utf-8")
    print(f"Linked {n} uncommitted entries to {short}.")


def cmd_status(a):
    if PENDING.exists():
        st = json.loads(PENDING.read_text(encoding="utf-8"))
        print(f"In progress: [{st['id']}] {st['title']} (started {st['started']})")
    else:
        print("No change in progress.")
    left = unreviewed_files()
    if left:
        print("Unreviewed files in the working tree:")
        for f in left:
            print(f"   {f}")


def cmd_abort(a):
    if PENDING.exists():
        st = json.loads(PENDING.read_text(encoding="utf-8"))
        PENDING.unlink()
        print(f"Dropped record [{st['id']}] (no code files touched).")
    else:
        print("No change in progress.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start"); s.add_argument("--title", required=True); s.add_argument("--force", action="store_true")
    f = sub.add_parser("finish"); f.add_argument("--allow-unreviewed", action="store_true")
    sub.add_parser("link-commit"); sub.add_parser("status"); sub.add_parser("abort")
    a = ap.parse_args()
    {"start": cmd_start, "finish": cmd_finish, "link-commit": cmd_link_commit,
     "status": cmd_status, "abort": cmd_abort}[a.cmd](a)


if __name__ == "__main__":
    main()

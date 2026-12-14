#!/usr/bin/env python3
"""Install the research workflow kit into an existing project.

Usage:
  python install.py /path/to/project            # install
  python install.py /path/to/project --dry-run  # show what would happen, change nothing
  python install.py /path/to/project --no-init  # install files only; don't create the directory layout

What it does (nothing is silently overwritten):
  - CLAUDE.md: copied if the project has none. If one exists, it is left untouched and the kit's
    rules are written to CLAUDE.research.md instead (see the printed instructions for merging).
  - .claude/settings.json: if it exists, the kit's hook is merged into it (original backed up);
    otherwise it is copied.
  - .claude/hooks/ and .claude/skills/research, .claude/skills/handoff: copied; any existing file
    that differs is backed up as <name>.bak-<timestamp> before being replaced.
  - Runs init_project.py to create missing folders (logs/, handoff/, STATUS.md, ...) and append .gitignore lines.
"""
import argparse
import datetime as dt
import filecmp
import json
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
TEMPLATE = KIT / "template"
STAMP = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
HOOK_CMD_MARKER = ".claude/hooks/protect_paths.py"

actions = []


def note(msg):
    actions.append(msg)
    print(msg)


def backup(path, dry):
    b = path.with_name(f"{path.name}.bak-{STAMP}")
    note(f"  backup   {path.name} -> {b.name}")
    if not dry:
        shutil.copy2(path, b)


def copy_file(src, dst, dry, rel):
    if dst.exists():
        if filecmp.cmp(src, dst, shallow=False):
            note(f"  same     {rel}")
            return
        backup(dst, dry)
        note(f"  replace  {rel}")
    else:
        note(f"  add      {rel}")
    if not dry:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def copy_tree(src_root, dst_root, dry, prefix):
    for src in sorted(p for p in src_root.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        rel = src.relative_to(src_root)
        copy_file(src, dst_root / rel, dry, f"{prefix}/{rel.as_posix()}")


def install_claude_md(target, dry):
    src, dst = TEMPLATE / "CLAUDE.md", target / "CLAUDE.md"
    if not dst.exists():
        note("  add      CLAUDE.md")
        if not dry:
            shutil.copy2(src, dst)
        return None
    if filecmp.cmp(src, dst, shallow=False):
        note("  same     CLAUDE.md")
        return None
    alt = target / "CLAUDE.research.md"
    note("  keep     CLAUDE.md (already exists; not modified)")
    copy_file(src, alt, dry, "CLAUDE.research.md")
    return alt


def install_settings(target, dry):
    src, dst = TEMPLATE / ".claude" / "settings.json", target / ".claude" / "settings.json"
    kit = json.loads(src.read_text(encoding="utf-8"))
    if not dst.exists():
        note("  add      .claude/settings.json")
        if not dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        return
    try:
        cur = json.loads(dst.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        alt = dst.with_name("settings.research.json")
        note("  ⚠ .claude/settings.json is not valid JSON; left untouched. Kit settings written to "
             ".claude/settings.research.json — merge the \"hooks\" section by hand.")
        if not dry:
            shutil.copy2(src, alt)
        return
    existing = json.dumps(cur.get("hooks", {}))
    if HOOK_CMD_MARKER in existing:
        note("  same     .claude/settings.json (protection hook already registered)")
        return
    backup(dst, dry)
    hooks = cur.setdefault("hooks", {})
    hooks.setdefault("PreToolUse", []).extend(kit["hooks"]["PreToolUse"])
    note("  merge    .claude/settings.json (added the PreToolUse protection hook; other settings kept)")
    if not dry:
        dst.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="path to the existing project (its git root)")
    ap.add_argument("--dry-run", action="store_true", help="show what would happen without changing anything")
    ap.add_argument("--no-init", action="store_true", help="don't create the directory layout")
    a = ap.parse_args()

    target = Path(a.project).expanduser().resolve()
    if not target.is_dir():
        sys.exit(f"Not a directory: {target}")
    r = subprocess.run(["git", "-C", str(target), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{target} is not a git repository. The change-recording workflow needs git.\n"
                 f"Run `git init` there (and make a first commit), then run this installer again.")
    if Path(r.stdout.strip()).resolve() != target:
        sys.exit(f"{target} is inside the git repository {r.stdout.strip()}.\n"
                 f"Install into the repository root instead.")

    dry = a.dry_run
    print(f"{'[DRY RUN] ' if dry else ''}Installing research kit into {target}\n")
    alt = install_claude_md(target, dry)
    install_settings(target, dry)
    copy_tree(TEMPLATE / ".claude" / "hooks", target / ".claude" / "hooks", dry, ".claude/hooks")
    copy_tree(TEMPLATE / ".claude" / "skills", target / ".claude" / "skills", dry, ".claude/skills")

    if not a.no_init:
        print("\nDirectory layout:")
        if dry:
            print("  (dry run) would run init_project.py: creates any missing of src/ tests/ spec/ sandbox/ analysis/ "
                  "results/ logs/ configs/ data/ handoff/ and STATUS.md; appends .gitignore lines")
        else:
            subprocess.run([sys.executable, str(target / ".claude/skills/research/scripts/init_project.py")], cwd=target)

    existing_dirs = sorted(p.name for p in target.iterdir() if p.is_dir() and not p.name.startswith("."))
    print("\nNext steps:")
    n = 1
    if alt:
        print(f"  {n}. Your project already had a CLAUDE.md, so the kit's rules are in CLAUDE.research.md.")
        print("     Either merge them into CLAUDE.md by hand, or add this line to CLAUDE.md to load them:")
        print("       @CLAUDE.research.md")
        n += 1
    print(f"  {n}. Check that the layout matches your project. Top-level folders now: {', '.join(existing_dirs)}")
    print("     If your code/data live elsewhere (e.g. code/ instead of src/), edit the DENY/ASK lists at the top of")
    print("     .claude/hooks/protect_paths.py and the 'Layout' line in CLAUDE.md, or ask Claude to propose the change.")
    n += 1
    print(f"  {n}. Commit the installed files before the first change (otherwise change.py reports them as unreviewed):")
    print(f"       cd {target}")
    print("       git add .claude CLAUDE*.md STATUS.md .gitignore spec/README.md sandbox/README.md '*.gitkeep'")
    print("       git commit -m \"Add research workflow kit\"")
    print("     Check `git status` first if you had other uncommitted work.")
    n += 1
    print(f"  {n}. Recommended: make raw data read-only: chmod -R a-w data/")
    n += 1
    print(f"  {n}. Restart Claude Code in the project; run /hooks to confirm the hook and /research to confirm the skill.")
    n += 1
    print(f"  {n}. Keep the default permission mode (ask before edits); don't enable auto-accept edits.")
    if dry:
        print("\n[DRY RUN] Nothing was changed.")


if __name__ == "__main__":
    main()

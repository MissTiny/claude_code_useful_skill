#!/usr/bin/env python3
"""Create the research directory layout in the project root. Existing files and folders are never overwritten.

Usage (from the project root): python .claude/skills/research/scripts/init_project.py
"""
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"

DIRS = ["src", "tests", "spec", "sandbox", "analysis", "results", "logs/patches", "logs/discussions", "configs", "data", "handoff"]
GITIGNORE_LINES = [
    "# research workflow",
    "logs/.pending.json",
    "results/**/*.pt",
    "results/**/*.ckpt",
    "results/**/*.npy",
    "results/**/*.npz",
    "__pycache__/",
    ".claude/**/*.bak-*",
]


def main():
    root = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or ".")
    for d in DIRS:
        p = root / d
        if not p.exists():
            p.mkdir(parents=True)
            (p / ".gitkeep").touch()
            print(f"Created {d}/")
    spec = root / "spec" / "README.md"
    if not spec.exists():
        shutil.copy(TEMPLATES / "spec.md", spec)
        print("Created spec/README.md (spec template)")
    status = root / "STATUS.md"
    if not status.exists():
        shutil.copy(TEMPLATES / "status.md", status)
        print("Created STATUS.md (status template)")
    sb = root / "sandbox" / "README.md"
    if not sb.exists():
        sb.write_text("# sandbox/\n\nNew features and exploratory ideas start here. Code may import src/ but must not modify it.\n"
                      "One file or subfolder per attempt, starting with: what is being tried, related spec entry, "
                      "how it's verified, status (in progress / accepted / abandoned).\n",
                      encoding="utf-8")
        print("Created sandbox/README.md")
    gi = root / ".gitignore"
    existing = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    add = [l for l in GITIGNORE_LINES if l not in existing]
    if add:
        with gi.open("a", encoding="utf-8") as f:
            f.write(("\n" if existing else "") + "\n".join(add) + "\n")
        print("Appended to .gitignore: " + ", ".join(l for l in add if not l.startswith("#")))
    print("\nRecommended: make raw data read-only as the last line of defense: chmod -R a-w data/")


if __name__ == "__main__":
    main()

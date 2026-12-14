# Research workflow kit: installation

## Contents
```
install.py                             Installer (safe merge into an existing project)
INSTALL.md                             This file
CHANGELOG.md                           Changes to the template itself
template/                              Everything that goes into the project root:
  CLAUDE.md                              Rules (loaded every session; version and last-updated date at the top)
  .claude/settings.json                  Registers the directory-protection hook
  .claude/hooks/protect_paths.py         Three-tier directory protection
  .claude/skills/research/               /research skill
    SKILL.md                             Procedures
    reference/verification.md            Verification methods
    templates/                           Change proposal, stop report, results README, analysis header,
                                         docstring, spec, STATUS, discussion record
    scripts/change.py                    Records patch + snapshot + log after each review
    scripts/env_snapshot.py              Experiment environment snapshot
    scripts/data_fingerprint.py          Data version fingerprint
    scripts/init_project.py              Creates the directory layout
  .claude/skills/handoff/                /handoff skill (switching devices)
    SKILL.md                             Departure and arrival procedures
    scripts/handoff.py                   Departure record / arrival check (file manifest, git, environment,
                                         hook, absolute paths, auto-memory backup)
```

## Install (recommended: installer)
The project must be a git repository (run `git init` and make a first commit if it isn't).

1. Preview what will happen; nothing is changed:
   ```bash
   python research-kit/install.py /path/to/your/project --dry-run
   ```
2. Install:
   ```bash
   python research-kit/install.py /path/to/your/project
   ```
   - No CLAUDE.md in the project → the kit's is copied. An existing CLAUDE.md is **never modified**; the kit's rules go to `CLAUDE.research.md`. Merge them by hand, or add the line `@CLAUDE.research.md` to your CLAUDE.md to load them.
   - An existing `.claude/settings.json` keeps all its settings; the protection hook is added to it, and the original is backed up as `settings.json.bak-<time>`.
   - Any existing kit file that differs (e.g. when upgrading) is backed up as `<name>.bak-<time>` before being replaced.
   - Missing folders (logs/, handoff/, spec/, STATUS.md, …) are created; existing ones are left alone. Add `--no-init` to skip this.
3. If your project uses different folder names (e.g. `code/` instead of `src/`), edit the `DENY`/`ASK` lists at the top of `.claude/hooks/protect_paths.py` and the "Layout" line in CLAUDE.md, or ask Claude to propose the change. With different names, consider `--no-init` so empty src/ tests/ folders aren't created.
4. Commit the installed files before the first change, otherwise `change.py` reports them as unreviewed (the installer prints the exact command; check `git status` first if you had other uncommitted work):
   ```bash
   git add .claude CLAUDE*.md STATUS.md .gitignore spec/README.md sandbox/README.md '*.gitkeep'
   git commit -m "Add research workflow kit"
   ```
5. Recommended: make the raw data read-only as the last line of defense: `chmod -R a-w data/`
6. Restart Claude Code. In the project, run `/hooks` to confirm the protection hook is loaded and `/research` to confirm the skill is available.
7. Keep the default permission mode (ask before every edit). Don't turn on auto-accept edits.

## Install by hand
Copy the **contents** of `template/` into the project root, including the hidden `.claude` folder (in macOS Finder press Cmd+Shift+. to show hidden files), or from a terminal:
```bash
cp -R research-kit/template/. /path/to/your/project/
```
This overwrites an existing CLAUDE.md and .claude/settings.json, so merge those by hand if they exist. Then run `python .claude/skills/research/scripts/init_project.py` from the project root and continue with steps 3–7 above.

## Directory protection (hook)
| Tier | Paths | Behavior |
|---|---|---|
| Deny | data/ | Claude can't modify it with edit tools or common shell commands |
| Ask | src/ tests/ spec/ configs/ requirements*.txt environment.yml CLAUDE.md .claude/ | Prompts you every time; proceeds only if you approve |
| Ask | git add/commit/restore/checkout/reset/stash etc.; pip/conda install/uninstall | Same as above |
| Not intercepted | sandbox/ analysis/ results/ logs/ | Governed by the rules in CLAUDE.md |

To adjust, edit the `DENY` and `ASK` lists at the top of `protect_paths.py`.
Limitation: the hook sees edit tools and shell commands, but not files written from inside a Python script, so the real backstop for data/ is the read-only permission in step 3.

## Everyday flow (one code change)
1. You give a task → Claude writes a change proposal (with verification plan and scope) → you approve
2. Claude makes the change and runs the verification
3. You review hunk by hunk in VS Code's Source Control view: stage = accept, revert = reject
4. Tell Claude "review done" → Claude runs `change.py finish`, saves the patch, and fills in the log
5. Commit whenever you like, then have Claude run `change.py link-commit`

## Traceable without committing
Each review leaves three things:
- `logs/YYYY-MM-DD.md`: a log entry (what changed, why, which equation, verification result)
- `logs/patches/<id>.patch`: the accepted change, human-readable, replayable with `git apply`
- `refs/research/<id>`: a hidden snapshot of the full reviewed code in the staging area

Useful commands:
```bash
git for-each-ref refs/research            # list all snapshots
git show refs/research/2026-12-13_003 --stat
git diff refs/research/2026-12-13_001 refs/research/2026-12-13_004   # compare two points in time
git checkout refs/research/2026-12-13_003 -- src/model.py           # restore a file from a point in time
```
Snapshots are not on any branch; they don't affect git log, your branches, or the staging area, and aren't pushed by default.

## Record system
| File | What it records |
|---|---|
| STATUS.md | Current state: task, progress, pending approvals, next steps (overwritten) |
| logs/YYYY-MM-DD.md + logs/patches/ | Every code change |
| logs/discussions/YYYY-MM-DD.md | Discussion conclusions and the reasoning behind them |
| spec/ | Settled formulas and design decisions |
| results/<dir>/README.md | Every experiment |

Conversation history and Claude Code's auto memory stay on the local machine and don't travel with the folder, so anything important must end up in the files above.

## Switching devices
- Before leaving, tell Claude "handoff" or "switching devices": it handles in-progress changes, moves important auto-memory content into project files, updates STATUS.md for your review, and records the file manifest and environment (handoff/<time>_depart/).
- Close Claude Code, then from the project's parent directory pack the folder: `tar -cf <project>.tar <project>` (add `z` to compress if the data is mostly text). Copy the archive to the new device (e.g. via external drive) and extract it there.
- On the new device, activate or recreate the conda environment (`conda env create -f handoff/<time>_depart/environment.yml`), open Claude Code, and say "on the new device": it checks file integrity, git state, dependency versions, and the hook, then reports where things stand and waits for your go-ahead.
- Keep the old copy until the arrival check passes.

## Worktree notes
- Track sandbox/ in git; don't put it in .gitignore.
- If the project was installed with `pip install -e .`, a worktree may import src from the main checkout. Check the import path before running, as described at the end of verification.md.
- The hook resolves paths against the git root of the file being changed, so it works inside worktrees too.

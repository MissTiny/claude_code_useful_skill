---
name: handoff
description: Handoff when switching devices. Run the departure procedure when the user says "handoff", "switching devices", "wrapping up to move", "交接", or "要换设备"; run the arrival procedure when the user says "on the new device", "switched devices", "arrived", or "已更换新设备". The project moves by copying the whole folder; data travels with it.
argument-hint: "[depart | arrive]"
---

# Device handoff

Migration method: copy the whole project folder (including `.git`, `.claude`, `data/`) to the new device.
Travels with it: code, staging area, hidden snapshots, logs, STATUS.md, data.
Does **not** travel: Claude's conversation history, Claude Code auto memory, personal settings, the conda environment.
So the core of a handoff is: move what exists only in the conversation and auto memory into project files, and verify integrity on the new device.

Talk to the user in the language they use.
Script: `H=.claude/skills/handoff/scripts/handoff.py` (read-only checks; installs nothing, changes no code)

If it's unclear whether the user is leaving or arriving, ask.

---

## Departure

1. **Nothing running**: ask whether any experiment or training is still running; if so, wait for it to finish or let the user decide to stop it.
2. **Changes in progress**: run `python .claude/skills/research/scripts/change.py status`.
   - A change in progress → decide with the user whether to finish it (complete the review first) or abort it.
   - Unreviewed files in the working tree → tell the user. Copying the whole folder preserves them as they are, so they don't have to be resolved, but note them in STATUS.md.
3. **Migrate auto memory** (do this before running `python $H depart`, because the conclusions go into project files):
   - Ask the user to run `/memory` in Claude Code and open the auto-memory folder, or read this project's `memory/` directory under `~/.claude/projects/` (needs the user's OK to read outside the project).
   - Sort each item and list them for the user to confirm:
     - Project progress, open questions → STATUS.md
     - Decisions discussed and their reasons → `logs/discussions/`
     - Formulas or design decisions → propose for spec/ (needs approval)
     - Ways the user corrected Claude that are long-term rules → propose for CLAUDE.md (needs approval)
     - Everything else → leave it; the script backs up the original files into handoff/
4. **Fill in discussion records**: review conclusions from this session that haven't been recorded yet, and write them to `logs/discussions/` in the research skill's format.
5. **Update STATUS.md** fully per the research skill's template, and add "YYYY-MM-DD left <device>" under "Handoff history". Then **ask the user to read it** and add any background Claude doesn't know or missed.
6. **Run the departure check**: first confirm the project's conda environment is active, then run
   ```bash
   python $H depart          # add --hash-all for byte-level checks on very large data (slow)
   ```
   Tell the user the key points of `summary.md`, especially:
   - Absolute-path scan: if anything was found, list it and ask whether to fix it now via the research change procedure, or note it in STATUS.md for the new device.
   - Whether the conda environment export succeeded.
7. **Copy instructions** (tell the user):
   - Close Claude Code before copying.
   - The hidden folders `.git` and `.claude` must be included. Safest is to pack the folder into a single archive from the project's parent directory: `tar -cf <project>.tar <project>` (add `z` to compress if the data is mostly text), copy it (e.g. to an external drive), and extract it on the new device: `tar -xf <project>.tar -C <target dir>`.
   - Don't copy the bare folder onto FAT32/exFAT drives (4 GB file limit, lost permissions, `._` files on macOS), and don't sync `.git` through cloud drives.
   - Keep the old copy until the arrival check passes.
   - On the new device, activate or recreate the conda environment, open Claude Code, and say "on the new device".

## Arrival

1. **Environment**: ask whether the project's conda environment is active. If it doesn't exist yet, give the user the command to run or approve:
   ```bash
   conda env create -f handoff/<latest>_depart/environment.yml
   ```
   Claude doesn't install or upgrade any package on its own.
2. **Run the arrival check**: `python $H arrive`
3. **Report `report.md` item by item**:
   - Missing files, size or checksum mismatches → stop and ask the user to copy again from the old device; don't continue working.
   - git fsck errors, or staging area / HEAD / snapshot count differ from departure → stop and report.
   - Missing packages or version differences → list them and let the user decide; warn that version differences can affect reproducibility.
   - Absolute paths → propose fixes via the research change procedure.
   - Hook test failed → ask the user to run `/hooks` in Claude Code to check.
4. **Auto memory**: tell the user that auto memory on this device is empty and the old backup is in `handoff/<departure dir>/auto_memory/`. Important content was already moved into project files at departure, so the backup usually doesn't need restoring; the user decides if any item should be.
5. **Restore working state**: read STATUS.md, the latest change log, and discussion records, then report to the user: current task, current step, pending approvals, next steps.
6. **Record the arrival**: add "YYYY-MM-DD arrived on <device>; handoff/<arrival dir>" under "Handoff history" in STATUS.md.
7. Wait for the user's go-ahead before resuming work.

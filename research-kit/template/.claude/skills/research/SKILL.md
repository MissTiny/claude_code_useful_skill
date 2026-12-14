---
name: research
description: Research code workflow. Use whenever changing code or specs in src/ tests/ spec/ configs/, trying ideas in sandbox/, running experiments or training, making plots or compiling results in analysis/, or recording change logs. Defines change proposals, minimal changes, verification, hunk-by-hunk review in VS Code, patch and log records, and experiment records.
argument-hint: "[task description]"
---

# Research code workflow

CLAUDE.md holds the rules; this skill holds the procedures. If they conflict, CLAUDE.md wins; report the conflict.
Talk to the user in the language they use; the quoted messages below are templates to translate as needed.

Scripts (relative to the project root): `S=.claude/skills/research/scripts`
- `change.py`: records each reviewed change (patch + snapshot + log)
- `env_snapshot.py`: experiment environment snapshot
- `data_fingerprint.py`: data path and version fingerprint
- `init_project.py`: creates the directory layout (run once at setup)

Identify the task type and follow the matching procedure:

| Task | Procedure |
|---|---|
| Change src/ tests/ spec/ configs/ | A. Code change |
| Try a new feature or idea | B. Sandbox → migrate once accepted |
| Run experiments / training / GPU jobs | C. Experiment |
| Make plots / compile results | D. Analysis |
| Update progress, record discussion conclusions | E. Status and discussion records |
| A rule worth keeping long-term comes up | F. Suggest CLAUDE.md updates |
| Switching devices | Use the `/handoff` skill |

In any procedure, if verification fails, the same problem fails after 2–3 attempts, a change outside the approved scope is needed, the spec contradicts itself or the code, or protected items would be touched → stop immediately and report using [templates/stop_report.md](templates/stop_report.md).

Every procedure updates STATUS.md and discussion records at the milestones listed in "E. Status and discussion records".

---

## A. Code change

1. **Read**: read the relevant spec entries and existing code. Find every affected call site (`grep` the function name). Read only; change nothing.
2. **Write the change proposal**: follow [templates/proposal.md](templates/proposal.md), including the verification plan (methods in [reference/verification.md](reference/verification.md)) and the full scope table. **Stop and wait for the user's explicit approval.**
3. **Start the record**: `python $S/change.py start --title "<title>"`
   - If it reports unreviewed changes already in the working tree: show the list to the user and wait for them to handle it. Don't add `--force` on your own.
4. **Implement**: change only the locations listed in the scope table.
   - One function or one logical unit at a time; split larger work into several changes, each going through the full procedure.
   - Don't touch formatting, names, comments, import order, or blank lines. Report problems you notice elsewhere; don't fix them.
   - Document new functions per [templates/docstring.md](templates/docstring.md).
   - No absolute paths (e.g. `/Users/...`, `C:\...`, `~/...`); paths are relative to the project root, and data locations are read from config files.
   - If something outside the scope must change → stop and report; don't change it first.
5. **Verify**: run the approved verification plan. Report "command + excerpt of the actual output".
   - On failure → stop and report. Never change tests, tolerances, evaluation methods, seeds, or data.
6. **Ask for review**: tell the user which files changed, then say:
   > Please review hunk by hunk in VS Code's Source Control view: open each file's diff; to **accept** a hunk, stage it (or select it and right-click → Stage Selected Ranges); to **reject** it, revert it (Revert Selected Ranges). Tell me when you're done.

   The staging area represents what the user has reviewed and accepted. Unless the user explicitly asks, don't run `git add / commit / restore / checkout / reset / stash / clean`, and don't change the staging area or commits any other way.
7. **Record**: once the user says the review is done, run `python $S/change.py finish`.
   - If it reports unreviewed files → tell the user and run it again once they're handled. For files unrelated to this change, add `--allow-unreviewed` only after the user confirms.
   - Open the entry just appended to `logs/YYYY-MM-DD.md` and fill in every `<<TODO>>`: what changed, why, the corresponding equation, verification (command + actual output), rejected hunks (compare your change with the patch), uncertainties / open issues.
   - Every change gets this record, committed or not. Don't write "last edited" times into code files; the log, patch, and git hold the timing.
   - If hunks were rejected, ask the user whether the approach should be adjusted; don't resubmit rejected content on your own.
8. **Committing is the user's call.** After the user commits, run `python $S/change.py link-commit` to link uncommitted log entries to that commit.

Other commands: `change.py status` shows the change in progress; `change.py abort` drops the record (code untouched).

## B. Sandbox exploration and migration

1. First describe briefly: what to try, which spec entry it relates to, how to tell whether it works, which files you plan to create. Wait for the user's approval.
2. Write code in `sandbox/<YYYY-MM-DD_topic>/`. It may import src/ but **must not modify src/**; to change a function from src/, copy it into the sandbox, modify the copy, and note where it came from.
3. Each file starts with: what is being tried, related spec entry, how it's verified, status (in progress / accepted / abandoned).
4. Before running, do the import check at the end of [reference/verification.md](reference/verification.md) (especially with worktrees or editable installs).
5. Honest results, no silent fallbacks, no unapproved hyperparameter changes, etc. all apply in the sandbox too.
6. Once the user accepts it, migrate: treat the migration as one or more "A. Code change" runs, citing `sandbox/...` as the source in the proposal. Afterwards set the sandbox file status to "accepted, migrated to src/... (log id)".

## C. Experiment

**Reproducibility requirements** (all experiments):
- Random seeds come from the config file; the code sets the seeds for `random`, `numpy`, and `torch` (if used) in one place at the entry point. If full determinism is needed (e.g. cuDNN deterministic mode), raise it in a change proposal.
- Pinned dependency versions: requirements.txt with exact versions, or environment.yml. If something isn't pinned, report it and suggest a fix; don't edit dependency files yourself.
- Every experiment records its command and a copy of its config files (env_snapshot.py does this).

1. **Confirm before running**: describe the command, config files, random seed, data, expected runtime, and resources (GPU / memory / disk). For full experiments, training, or GPU jobs, run only after the user approves.
2. **Create the directory**: `results/<YYYY-MM-DD_name>/`
3. **Environment snapshot** (before running):
   ```bash
   python $S/env_snapshot.py results/<dir> --cmd "<full command>" --config configs/<config>.yml
   ```
4. **Data fingerprint**: `python $S/data_fingerprint.py <data paths used...>` (for very large data use `--quick` and say so in the README).
5. **Run**: all outputs (logs, metrics, figures) go into the results directory. Save full stdout/stderr (e.g. `... 2>&1 | tee results/<dir>/run.log`).
   - The run must save **all parameters actually in effect** (config file + command-line overrides + code defaults, including random seeds) as `results/<dir>/params_resolved.yml`.
   - If the existing code doesn't save this file: tell the user before running and propose adding it via "A. Code change". If the user declines, note in the README "parameters come only from the config file and command line; defaults not recorded".
6. **Write README.md** per [templates/results_README.md](templates/results_README.md). It must include: the command run, all effective parameters (including random seeds, with their source), the data used (paths and versions), what the result is, and what it means. Copy every number verbatim from an output file and cite it. Failed experiments get a README too, describing the failure.

## D. Analysis and plotting

1. Describe what to plot or compile, which data it uses, and how it's computed. After the user approves, create or edit files in `analysis/` directly (no hunk-by-hunk review, but edits to existing analysis files still follow minimal-change rules).
2. New files start with the header in [templates/analysis_header.py](templates/analysis_header.py): creation time (actual time from the `date` command), purpose, what it does, input data paths and versions (from data_fingerprint.py), outputs.
3. When run, the script must print: each input's path, sample size, mean and range of key numeric columns, and number of missing values. If data is filtered, print sample sizes before and after.
4. After running, summarize the printed statistics for the user so they can check the figure used the right data.
5. Never silently drop data, truncate values, or change the aggregation to make a figure look better.

## E. Status and discussion records

Neither the conversation nor auto memory travels with the project folder, and neither is easy to review. Anything worth keeping goes into project files.

**STATUS.md** (project root, template [templates/status.md](templates/status.md)): keep it short and overwrite it; for details, only say where to look. Update it when:
- the user approves a change proposal, experiment plan, or sandbox attempt
- `change.py finish` is done and the log entry is filled in
- an experiment starts / ends and its README is written
- a stop report is written (note where things are stuck and what the user needs to decide)
- a discussion reaches a conclusion
- the user says they're wrapping up for the day

**Discussion records** (`logs/discussions/YYYY-MM-DD.md`, format [templates/discussion.md](templates/discussion.md)): add an entry when a discussion reaches a conclusion, including options considered, the choice and reasons, and rejected options.
- Record only what was actually discussed; mark Claude's suggestions as suggestions, not as the user's decisions.
- When a conclusion involves a formula or design decision, propose adding it to spec/ (spec changes need the user's approval) and note "pending / written to Sx" in the record.

After updating STATUS.md or a discussion record, tell the user in one sentence what was updated; no need to wait for approval.

## F. Suggest CLAUDE.md updates

**What's worth suggesting** (all must hold):
- Long-lived: applies to future tasks, not just this one.
- Project-wide: not a detail of one formula or experiment (those go in spec/ or discussion records).
- Not already in CLAUDE.md and not derivable from existing rules.
- Matters: without it, Claude would get something wrong. Things Claude does anyway don't need writing down.

Typical sources: the user corrected Claude; the same kind of mistake happened a second time; the user said "from now on…" or "always…"; a project-specific convention (naming, data formats, units, constraints on a library).

**How to suggest**: don't interrupt the current step; at the end of the step, add:
> 💡 Suggested CLAUDE.md addition (rule N / new rule):
> "<proposed wording, one or two sentences>"
> Reason: …. Add it?

- User approves → edit CLAUDE.md and update the "Last updated" line at the top with the actual date from `date`; if a rule was added or removed, bump the minor version (e.g. v1.2 → v1.3).
- User declines → don't suggest the same thing again; record it in a discussion record if useful.
- Also remind the user: a longer CLAUDE.md lowers adherence; past about 80 lines, suggest moving details into a skill.

---

## Honest-results check (before reporting any number)
- Was this number printed or saved by a run that actually happened? Which command or file is it from?
- Did I write "is" where I mean "should be"? If it wasn't run, say so.
- Did I leave out failed runs or unfavorable results?

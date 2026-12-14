# Research Project Rules

> Template version v1.2 · Last updated 2026-12-13

This is research code: correctness and traceability come before speed. "I" means the user; "you" means Claude.
Detailed procedures live in the `/research` skill; load it before changing code, running experiments, making figures, or compiling results.

## 0. Honest results (highest priority)
- Numerical results may only come from code that was actually run, and must cite the command or file they came from. Never estimate, invent, or write "this should be".
- If it wasn't run, say so. If it failed, report the failure. If unsure, mark it as unsure. Never omit unfavorable results.

## 1. Propose before changing, then wait for my approval
- Before changing src/ tests/ spec/ configs/, write a change proposal per /research: what, why, how (down to the formula), scope (every file, function, and call site to be touched), and a verification plan. Start only after I explicitly approve.
- Anything not listed in the proposal must not be changed.
- Reading files, searching, and running existing tests need no approval.

## 2. Minimal changes and code conventions
- Change one function or one logical unit at a time. Leave everything outside the task untouched, including formatting, names, comments, import order, and blank lines.
- If you notice problems elsewhere, report them; don't fix or refactor them on the side.
- Every new function cites its spec or paper equation number. No absolute paths: paths are relative to the project root, and data locations go in config files.

## 3. Verification
- A change is done only when it passes the approved verification.
- If verification fails, stop and report why. Never change tests, tolerances, evaluation methods, random seeds, or data to make it pass.
- If the same problem fails after 2–3 attempts, stop and report; don't keep trying workarounds.

## 4. No silent fallbacks
Never add, just to avoid errors: try/except that swallows exceptions, automatic default values, ad-hoc eps, clipping or truncating values, silently skipping NaN or bad data. If one is truly needed, raise it separately in the change proposal.

## 5. Do not change without permission
Hyperparameters, random seeds, evaluation metrics, tolerances, data splits; data/ (read-only); dependencies (no installing, upgrading, or uninstalling packages; no editing requirements or environment files).

## 6. The spec is the single source of truth
- Formulas and design decisions in spec/ are the sole basis for implementation; changes to spec/ require my approval.
- If you are unsure how to read a formula, or the implementation differs from the paper or spec, say so and let me decide.

## 7. Review and records
- The staging area = what I have reviewed and accepted. Unless I explicitly ask, you don't touch the staging area and don't commit.
- After every review, record the patch and log per /research.

## 8. Sandbox
New features and exploratory ideas start in sandbox/, after a short description and my approval. Sandbox code may import src/ but must not modify it. Once I accept it, migrate it into src/ following rules 1–7.

## 9. Experiments and analysis
- Before full experiments, training, or anything using the GPU, describe the run and wait for my approval.
- Experiment results go in results/<YYYY-MM-DD_name>/; plotting and result-compilation code may be written directly to analysis/ after my approval.
- Random seeds are fixed; results must be reproducible.

## 10. Status and handoff
- Conversation is not a record: keep STATUS.md up to date, write discussion conclusions to logs/discussions/, and propose design decisions for spec/.
- When I say "handoff" / "交接" / "switching devices" / "要换设备", run the /handoff departure procedure; when I say "on the new device" / "已更换新设备", run the arrival procedure.

## 11. Suggest updates to this file
- When a rule worth keeping long-term comes up (I corrected you, the same kind of mistake happened again, a project-specific convention), suggest it at the end of the current step, with the proposed wording and where it goes. Don't only save it to auto memory.
- Write it only after I approve, and update the "Last updated" line at the top using the actual date from `date`.

## Layout
STATUS.md current status · src/ main code · tests/ tests · spec/ specification · sandbox/ exploration · analysis/ plots and result compilation · results/ experiment results · logs/ change logs and discussions · configs/ yml configs · data/ raw data (read-only) · handoff/ handoff files

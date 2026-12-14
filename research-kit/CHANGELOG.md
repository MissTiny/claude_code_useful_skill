# Template changelog

Records changes to the template itself (CLAUDE.md, skills, hook, scripts). Project changes are recorded in logs/.

## v1.2 · 2026-12-13
- All documents, templates, script output, and hook messages translated to English. Rules unchanged.
- Handoff trigger phrases accept both English and Chinese.
- 安装说明.md renamed to INSTALL.md.
- Packaged as an installable folder: install.py (safe merge into existing projects, --dry-run, --no-init) + template/.
- init_project.py ignores installer backups (.claude/**/*.bak-*).

## v1.1 · 2026-12-13
- CLAUDE.md tightened; rule content unchanged:
  - Consistent wording: "I" = user, "you" = Claude
  - Former rules 7 and 8 merged into "7. Review and records"; "equation numbers" and "no absolute paths" moved into "2. Minimal changes and code conventions"
  - Former rules 9–12 renumbered 8–11; rules 0–6 keep their numbers (the hook message cites rule 5)
  - Date instruction moved from the header into rule 11

## v1.0 · 2026-12-13
- CLAUDE.md rules: honest results, propose before changing, minimal changes, verification, no silent fallbacks, no unapproved changes, spec as source of truth, review and git, records, sandbox, experiments and analysis, records and handoff, suggest updates to this file
- /research skill: code changes, sandbox, experiments, analysis, status and discussion records, suggesting CLAUDE.md updates
- /handoff skill: departure and arrival procedures for switching devices
- Hook: data/ denied; src/ tests/ spec/ configs/ dependency files CLAUDE.md .claude/ and git commands that change the staging area require confirmation
- Scripts: change.py, env_snapshot.py, data_fingerprint.py, init_project.py, handoff.py

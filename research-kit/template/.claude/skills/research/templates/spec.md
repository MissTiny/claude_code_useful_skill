# Specification (spec)

This folder is the **single source of truth** for implementation. If the code conflicts with it, stop and report; don't decide on your own.
Changes to this folder require approval.

## Numbering
- One id per formula or design decision: S1, S2, … (ids of deleted entries are never reused)
- Docstrings, change proposals, and logs refer to entries by these ids.
- When an entry matches the paper, note the paper's equation number, e.g. "S3 ↔ paper Eq. (7)".

## Notation
| Symbol | Meaning | Variable name | Shape |
|---|---|---|---|
| x | input | `x` | (B, D) |

## Entries

### S1 <name>
- Formula:
  $$ \text{...} $$
- Paper: Eq. (…), page …
- Implemented in: `src/xxx.py::func`
- Notes / differences from the paper: …
- Decision record: YYYY-MM-DD, why it was decided this way

### S2 <name>
…

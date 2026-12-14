# Discussion record format

File: `logs/discussions/YYYY-MM-DD.md`; append entries, numbered per day.
Record the **reasoning**, so someone who wasn't in the conversation (including you in a few months, or a new Claude session) can see why things were decided this way.

```markdown
## [YYYY-MM-DD #N] <one-line title>
- Question: what needed deciding
- Background / constraints: concerns the user raised, data or resource limits
- Options considered:
  - Option A: … (pros / cons)
  - Option B: …
- Conclusion: what was chosen
- Reasons: why
- Rejected options and why: …
- Still uncertain: …
- Follow-up: add to spec Sx (pending / written); related change or experiment id
```

Record only what Claude and the user **actually discussed**. Record the user's words and position faithfully, without adding reasons on their behalf; mark Claude's own suggestions as suggestions, not as the user's decisions.

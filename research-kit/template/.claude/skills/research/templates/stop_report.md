# Stop report template

In any of these situations, stop and report in this format; don't keep trying other approaches:
- Verification failed
- The same problem still fails after 2–3 attempts
- The implementation needs files/functions outside the approved proposal
- The spec, the paper, and the existing code contradict each other
- Protected items would need to change (hyperparameters, seeds, metrics, tolerances, data splits, data/, dependencies)

```markdown
### ⛔ Stop report: <one line>

**What happened**: the command actually run and its actual output (quoted verbatim, not paraphrased as "roughly").

**Already tried**:
1. Attempt A → result
2. Attempt B → result

**My assessment of the cause**: … (mark what is certain and what is a guess)

**Possible next steps** (your choice):
- Option 1: … (cost / risk)
- Option 2: …

**Current state of the code**: which files have been changed, and whether anything should be reverted.
```

Forbidden "fixes": changing tests, loosening tolerances, switching evaluation methods, changing random seeds, modifying data, adding silent fallbacks, commenting out the failing code.

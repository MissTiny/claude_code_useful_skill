# Change proposal template

Before every change to src/, tests/, spec/, configs/, or dependencies, write the proposal in this format, then **stop and wait for the user's explicit approval**.
Don't start until the user gives a clear yes ("approved", "go ahead", "start", etc.).

```markdown
### Change proposal: <one-line title>

**1. What**
- File / function: `src/xxx.py::function_name`
- One sentence describing the change.

**2. Why**
- Motivation; the corresponding spec entry or paper equation (e.g. spec S3 / paper Eq. (7)).

**3. How**
- Formula level: the formula to implement (LaTeX or clear pseudocode), mapping each symbol to its variable name and tensor shape.
- Code level: the key steps.
- Differences from the paper/spec: list each one, or "none".
- Points I'm unsure about: list them with my best guess for the user to decide, or "none".

**4. Scope (anything not listed will not be touched)**
| File | Function / location | Type of change | Reason |
|---|---|---|---|
| src/xxx.py | function_name | Change implementation | Main change |
| src/yyy.py | caller_a (line NN) | Update call | Signature change |
| tests/test_xxx.py | new test_... | New test | Verifies S3 |

**5. Fallback requests** (try/except, default values, eps, clip, skipping NaN, etc.)
- None / or: location, exact code, reason, what happens without it.

**6. Verification plan**
- Method: (chosen from reference/verification.md, and why)
- Concrete checks: input → expected property or value → tolerance (and why that tolerance)
- Command: `pytest tests/test_xxx.py -q`
- New tests: list each test name and what it checks, or "none"
- What this verification **cannot** prove: … (state the blind spots)

**7. Protected items**
- Hyperparameters / random seeds / evaluation metrics / tolerances / data splits / dependencies: not affected / or list each.
```

After writing it, ask only: "Do you approve this change proposal?"

# Verification methods

The verification plan is proposed in the change proposal and approved by the user. Principles:

- **Don't grade your own homework**: expected values come from the spec, the paper, analytic solutions, or an independent implementation, never from the output of the code just written.
- **Justify tolerances**: state why the tolerance is what it is (float32 relative error around 1e-6, accumulated rounding, convergence threshold of an iterative method…). Once approved, a tolerance is never changed to make a test pass.
- **Report raw output**: write "command + excerpt of actual output", not "tests passed, result is roughly…".
- **State blind spots**: every method leaves something unproven; say what.

## Methods

| Method | When to use | Proves | Doesn't prove |
|---|---|---|---|
| A. Reference implementation | A computation was optimized / vectorized / refactored | New and old agree on the given inputs | Misunderstandings shared by both |
| B. Analytic solution / small hand-worked case | Implementing a formula | The formula is right in special cases | The general case, numerical stability |
| C. Gradient check | Hand-written gradients, custom autograd, loss functions | Gradients match finite differences | Whether the forward formula is right |
| D. Invariants and properties | Almost any computation | Bugs that break basic properties | Bugs that keep the properties but give wrong values |
| E. Parameter recovery on synthetic data | Estimation / fitting / inference methods | The method recovers known parameters | Model misspecification on real data |
| F. Overfit a tiny batch | Training pipelines | Model, loss, and optimizer work together to reduce loss | Generalization, whether hyperparameters are good |
| G. Regression comparison | Changes that should not alter results (refactoring, performance) | Output on fixed inputs is identical to before | Cases that were already wrong |
| H. Determinism check | Anything involving randomness | Same seed gives the same result twice | Whether the result is correct |
| I. Edge and invalid inputs | Public functions | Behavior on empty, single-element, extreme, NaN inputs matches the spec (errors where errors are due) | Correctness on normal inputs |
| J. Independent review | Core algorithms, high-risk changes | Problems the implementer can't see | — |

## Examples

**A. Reference implementation**
```python
def ref_pairwise_dist(X):  # naive loop: slow but obviously correct
    n = len(X); D = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            D[i, j] = np.sqrt(((X[i] - X[j]) ** 2).sum())
    return D

def test_pairwise_matches_reference():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(50, 8))
    np.testing.assert_allclose(pairwise_dist(X), ref_pairwise_dist(X), rtol=1e-10, atol=1e-12)
```

**C. Gradient check (PyTorch, float64)**
```python
from torch.autograd import gradcheck
x = torch.randn(4, 3, dtype=torch.float64, requires_grad=True)
assert gradcheck(my_fn, (x,), eps=1e-6, atol=1e-6)
```

**D. Invariants**: probabilities sum to 1, covariance matrices are symmetric positive semi-definite, shapes and dtypes, conserved quantities, monotonicity, invariance/equivariance under input permutation, known limiting cases.

**E. Parameter recovery**: generate data from known θ* → fit → check that θ̂ lies within a pre-agreed error range; repeat across several seeds and report the distribution, not the best-looking run.

**G. Regression comparison**: before the change, save outputs on fixed inputs (to sandbox/ or tests/fixtures/, with approval); after the change, compare element by element.

**I. Invalid inputs**: on NaN, empty input, or invalid parameters, the code should **raise an explicit error**, never silently return a default. Tests should check `pytest.raises(...)`.

**J. Independent review**: start a subagent and give it only the relevant spec entries and this change's diff (not the implementation conversation). Ask it to check formulas, shapes, and edge cases item by item and list concerns. Pass its review to the user verbatim.

## Choosing
- New formula: B + D (+ C if gradients are involved)
- Performance work / refactoring: A or G, mandatory
- New estimation / learning method: E + F
- Randomness involved: add H
- Core algorithms or anything behind the paper's main results: add J

## Import check for sandbox / worktrees
If the project was installed with `pip install -e .`, code run from a worktree or the sandbox may import src from **a different directory**. Before verifying, confirm:
```python
import src, inspect; print(inspect.getfile(src))  # replace with the project's actual package name
```
If the path is wrong, stop and report; don't verify against the wrong code.

# Docstring format for new functions

Every new function gets a docstring with at least: purpose, the corresponding spec or paper equation number, and the shape/meaning of arguments and return values.
No "last edited" times; git and logs/ record timing.

```python
def kl_gaussian(mu, logvar):
    """KL divergence between a diagonal Gaussian q(z|x)=N(mu, diag(exp(logvar))) and the standard normal N(0, I).

    Corresponds to: spec S3; paper Eq. (7).

    Args:
        mu:     (batch, latent_dim) mean
        logvar: (batch, latent_dim) log variance
    Returns:
        (batch,) KL per sample, summed over latent dims, not averaged over the batch
    """
```

When changing an existing function: update the docstring if the change affects its purpose, equation reference, or shapes; otherwise leave it alone.

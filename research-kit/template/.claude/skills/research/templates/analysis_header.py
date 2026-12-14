"""
<file_name>.py: <one-line description>

Created: YYYY-MM-DD HH:MM (timezone)
Purpose: why this script is needed, what question it answers
What it does:
  1. Reads …
  2. Computes … (spec/paper …)
  3. Writes figures/tables to …
Input data (path + version, from data_fingerprint.py):
  - data/raw/xxx.csv | sha256:xxxxxxxxxxxx | modified YYYY-MM-DD
  - results/2026-12-13_baseline/metrics.json | sha256:xxxxxxxxxxxx
Outputs:
  - analysis/figures/xxx.png
Run: python analysis/<file_name>.py
"""
from pathlib import Path

INPUTS = {
    "main": Path("data/raw/xxx.csv"),
}


def report_inputs(df_by_name):
    """Print each input's path and key statistics at runtime, so the data behind a figure can be checked.

    df_by_name: {name: pandas.DataFrame}
    """
    for name, df in df_by_name.items():
        print(f"[input] {name}: {INPUTS.get(name, '?')}")
        print(f"        n = {len(df)}, columns = {list(df.columns)}")
        num = df.select_dtypes("number")
        if not num.empty:
            desc = num.describe().T[["mean", "min", "max"]]
            print(desc.to_string())
        n_missing = int(df.isna().sum().sum())
        print(f"        total missing values = {n_missing}")


# Note: don't silently drop NaN, truncate values, or change the aggregation to make a figure look better.
# If filtering is needed, print sample sizes before and after, and explain why in the header.

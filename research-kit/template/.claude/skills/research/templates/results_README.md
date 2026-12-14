# Experiment: <name>

> Claude fills this in after the experiment. Every number must be **copied verbatim** from the output files listed below, with its source.

## Basics
- Date: YYYY-MM-DD (start HH:MM, end HH:MM, duration)
- Purpose: what question this experiment answers
- Related: spec entry / paper equation / change log id (e.g. logs/2026-12-13.md [2026-12-13_002])

## How it was run
- Command:
  ```bash
  python src/train.py --config configs/xxx.yml
  ```
- Config file: `configs/xxx.yml` (copy in `env/`)
- Code version: git HEAD `xxxxxxx`; uncommitted changes: yes/no (see `env/uncommitted.patch`)
- Environment: see `env/snapshot.txt`, `env/pip_freeze.txt`, `env/conda_env.yml`
- Hardware: …

## Parameters
Every parameter **actually in effect** for this run: config file values, command-line overrides, and code defaults that were used.
Copy values verbatim from `params_resolved.yml` (the final parameters saved at runtime); don't infer them from the config file.

| Parameter | Value | Source (config file / command line / default) | Differs from baseline? |
|---|---|---|---|
| seed | 0 | configs/xxx.yml | No |
| learning_rate | | | |
| batch_size | | | |
| epochs | | | |
| … | | | |

- Full parameter file: `params_resolved.yml`
- Parameter differences from the comparison (baseline) experiment: list each; "none" if there's no comparison.

## Data used
(generated with data_fingerprint.py)
| Path | Type | Size | Time | Fingerprint |
|---|---|---|---|---|
| | | | | |

- Data split: … (from which config/file)

## Output files
| File | Contents |
|---|---|
| metrics.json | … |
| fig_xxx.png | … |

## What the result is
(only numbers actually output; cite the file/log line for each)
| Metric | Value | Source |
|---|---|---|
| | | |

## What the result means
- What this result shows, and what it **doesn't** show.
- Comparison with the baseline / earlier experiments (name the results/ directory compared against).
- Anomalies or surprises: …
- Uncertainties: …

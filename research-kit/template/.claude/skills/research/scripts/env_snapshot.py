#!/usr/bin/env python3
"""Take an environment snapshot for an experiment, written to <results dir>/env/.

Records: time, command, Python version, platform, pip freeze, conda environment,
git HEAD, uncommitted changes (patch), GPU info (if any), copies of config files.

Usage:
  python env_snapshot.py results/2026-12-13_baseline \
      --cmd "python src/train.py --config configs/baseline.yml" \
      --config configs/baseline.yml
"""
import argparse
import datetime as dt
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return r.stdout if r.returncode == 0 else None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--cmd", required=True, help="the full command for this experiment")
    ap.add_argument("--config", action="append", default=[], help="config file; may be repeated")
    a = ap.parse_args()

    env_dir = Path(a.outdir) / "env"
    env_dir.mkdir(parents=True, exist_ok=True)

    head_raw = run(["git", "rev-parse", "HEAD"])
    head = head_raw.strip() if head_raw else "(no git or no commits)"
    dirty = run(["git", "status", "--porcelain"]) or ""
    if dirty.strip():
        (env_dir / "git_status.txt").write_text(dirty, encoding="utf-8")
        if head_raw:
            (env_dir / "uncommitted.patch").write_text(run(["git", "diff", "HEAD", "--binary"]) or "", encoding="utf-8")

    freeze = run([sys.executable, "-m", "pip", "freeze"])
    if freeze is not None:
        (env_dir / "pip_freeze.txt").write_text(freeze, encoding="utf-8")
    conda = run(["conda", "env", "export", "--no-builds"])
    if conda:
        (env_dir / "conda_env.yml").write_text(conda, encoding="utf-8")
    gpu = run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv"])

    copied = []
    for c in a.config:
        src = Path(c)
        if src.exists():
            shutil.copy2(src, env_dir / src.name)
            copied.append(src.name)
        else:
            print(f"⚠ Config file not found: {c}")

    if dirty.strip():
        dirty_note = "yes, see env/git_status.txt" + (", env/uncommitted.patch (untracked new files are not in the patch)" if head_raw else "")
    else:
        dirty_note = "none"
    lines = [
        f"Time: {dt.datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"Command: {a.cmd}",
        f"Python: {sys.version.split()[0]} ({sys.executable})",
        f"Platform: {platform.platform()}",
        f"git HEAD: {head}",
        f"Uncommitted changes: {dirty_note}",
        f"pip freeze: {'env/pip_freeze.txt' if freeze is not None else 'failed'}",
        f"conda environment: {'env/conda_env.yml' if conda else 'conda not detected'}",
        f"GPU: {gpu.strip().splitlines()[1:] if gpu else 'none / not detected'}",
        f"Config copies: {', '.join(copied) if copied else 'none'}",
    ]
    (env_dir / "snapshot.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

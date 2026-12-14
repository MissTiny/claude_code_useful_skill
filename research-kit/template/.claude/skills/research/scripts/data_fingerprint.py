#!/usr/bin/env python3
"""Fingerprint input data as its "version": path, size, modification time, sha256.

File: sha256 of the contents.
Folder: hash over (relative path, sha256) of every file inside, sorted by path.
For very large data use --quick: hashes (path, size, mtime) only; fast but doesn't check contents.

Usage:
  python data_fingerprint.py data/raw/train.csv data/raw/images/
  python data_fingerprint.py data/raw --quick
"""
import argparse
import datetime as dt
import hashlib
from pathlib import Path


def sha256_file(p, chunk=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def fmt_time(ts):
    return dt.datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds")


def fingerprint(path, quick):
    p = Path(path)
    kind = "quick" if quick else "sha256"
    if p.is_file():
        st = p.stat()
        digest = hashlib.sha256(f"{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest() if quick else sha256_file(p)
        return f"`{p.as_posix()}` | file | {st.st_size} bytes | modified {fmt_time(st.st_mtime)} | {kind}:{digest[:12]}"
    if p.is_dir():
        files = sorted(f for f in p.rglob("*") if f.is_file() and not f.name.startswith("."))
        h = hashlib.sha256()
        total, latest = 0, 0.0
        for f in files:
            st = f.stat()
            total += st.st_size
            latest = max(latest, st.st_mtime)
            part = f"{st.st_size}|{st.st_mtime_ns}" if quick else sha256_file(f)
            h.update(f"{f.relative_to(p).as_posix()}|{part}\n".encode())
        return (f"`{p.as_posix()}/` | folder | {len(files)} files, {total} bytes | "
                f"latest change {fmt_time(latest) if files else '-'} | {kind}:{h.hexdigest()[:12]}")
    return f"`{path}` | ⚠ not found"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    print("Path | Type | Size | Time | Fingerprint")
    for path in a.paths:
        print(fingerprint(path, a.quick))


if __name__ == "__main__":
    main()

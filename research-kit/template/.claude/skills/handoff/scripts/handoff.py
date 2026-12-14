#!/usr/bin/env python3
"""Device handoff: record before leaving, verify after arriving. Read-only checks; installs nothing, changes no code.

  python handoff.py depart [--hash-all]
      Saves into handoff/<time>_depart/:
        device.json        device info
        environment.yml    conda environment export (if available)
        pip_freeze.txt     packages in the current Python environment
        manifest.tsv       project file manifest (path, size, sha256)
        git.json           HEAD, branch, staging area, number of hidden snapshots
        auto_memory/       backup of Claude Code auto memory (if found)
        summary.md         check results (including absolute-path scan)

  python handoff.py arrive [--from handoff/<dir>]
      Compares against the latest depart record; writes handoff/<time>_arrive/report.md

By default sha256 is computed only for files <= 50 MB; larger files are compared by size.
--hash-all computes sha256 for every file (slow for large data).
Activate the project's conda environment first so the package comparison is meaningful.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

HASH_LIMIT = 50 * 1024 * 1024
SKIP_DIRS = {".git", "handoff", "__pycache__", ".ipynb_checkpoints", ".pytest_cache", ".mypy_cache"}
SCAN_DIRS = ["src", "tests", "configs", "analysis", "sandbox", "spec"]
SCAN_EXT = {".py", ".yml", ".yaml", ".json", ".toml", ".cfg", ".ini", ".sh", ".md", ".txt", ".ipynb", ".r", ".R"}
ABS_RE = re.compile(r"(/Users/[^/\s'\"]+|/home/[^/\s'\"]+|[A-Za-z]:\\\\?Users\\\\?)")


def run(cmd, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=cwd)
        return r.returncode, r.stdout, r.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return -1, "", str(e)


def project_root():
    code, out, _ = run(["git", "rev-parse", "--show-toplevel"])
    return Path(out.strip()) if code == 0 and out.strip() else Path.cwd()


ROOT = project_root()
HANDOFF = ROOT / "handoff"


def stamp():
    return dt.datetime.now().astimezone()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def iter_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            if p.is_file() and not p.is_symlink():
                yield p


def device_info():
    return {
        "hostname": platform.node(),
        "system": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "python_executable": sys.executable,
        "conda_env": os.environ.get("CONDA_DEFAULT_ENV"),
        "project_path": str(ROOT),
        "home": str(Path.home()),
        "time": stamp().isoformat(timespec="seconds"),
    }


def git_info():
    info = {}
    for key, cmd in {
        "head": ["git", "rev-parse", "HEAD"],
        "branch": ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        "index_tree": ["git", "write-tree"],
    }.items():
        code, out, _ = run(cmd, cwd=ROOT)
        info[key] = out.strip() if code == 0 else None
    code, out, _ = run(["git", "for-each-ref", "--format=%(refname)", "refs/research"], cwd=ROOT)
    info["research_snapshots"] = len(out.split()) if code == 0 else None
    code, out, _ = run(["git", "status", "--porcelain"], cwd=ROOT)
    info["status_porcelain"] = out if code == 0 else None
    return info


def pip_freeze():
    code, out, _ = run([sys.executable, "-m", "pip", "freeze"])
    return out if code == 0 else None


def parse_freeze(text):
    pkgs = {}
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_.\-]+)\s*(?:==\s*(\S+)|@\s*(.+))?", line)
        if m:
            pkgs[m.group(1).lower().replace("_", "-")] = m.group(2) or ("@ " + m.group(3) if m.group(3) else "?")
    return pkgs


def scan_abs_paths(extra_patterns=()):
    hits = []
    pats = [ABS_RE] + [re.compile(re.escape(p)) for p in extra_patterns if p]
    for d in SCAN_DIRS:
        base = ROOT / d
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix not in SCAN_EXT or p.stat().st_size > 2 * 1024 * 1024:
                continue
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            try:
                for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                    if any(pt.search(line) for pt in pats):
                        hits.append(f"{p.relative_to(ROOT).as_posix()}:{i}: {line.strip()[:120]}")
            except OSError:
                pass
    return hits


def find_auto_memory():
    """Claude Code auto-memory directory (default ~/.claude/projects/<project>/memory/). The folder-name encoding is a best guess."""
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")).expanduser()
    projects = config / "projects"
    if not projects.exists():
        return []
    encoded = re.sub(r"[^A-Za-z0-9]", "-", str(ROOT))
    exact = projects / encoded / "memory"
    if exact.is_dir():
        return [exact]
    tail = re.sub(r"[^A-Za-z0-9]", "-", ROOT.name)
    return [d / "memory" for d in projects.iterdir() if d.is_dir() and d.name.endswith(tail) and (d / "memory").is_dir()]


# ---------------- depart ----------------
def depart(a):
    problems = []
    if (ROOT / "logs" / ".pending.json").exists():
        sys.exit("⚠ A change record is in progress (logs/.pending.json). Run change.py finish or abort first, then run the handoff.")

    out = HANDOFF / f"{stamp().strftime('%Y-%m-%d_%H%M%S')}_depart"
    out.mkdir(parents=True, exist_ok=True)

    dev = device_info()
    (out / "device.json").write_text(json.dumps(dev, ensure_ascii=False, indent=2), encoding="utf-8")

    code, env_yml, _ = run(["conda", "env", "export", "--no-builds"])
    if code == 0 and env_yml.strip():
        (out / "environment.yml").write_text(env_yml, encoding="utf-8")
    else:
        problems.append("Could not export the conda environment (no active conda environment, or conda not installed).")
    freeze = pip_freeze()
    if freeze is not None:
        (out / "pip_freeze.txt").write_text(freeze, encoding="utf-8")
    else:
        problems.append("pip freeze failed.")

    n_files = n_bytes = n_hashed = 0
    with (out / "manifest.tsv").open("w", encoding="utf-8") as f:
        f.write("path\tsize\tsha256\n")
        for p in sorted(iter_files()):
            st = p.stat()
            h = "-"
            if a.hash_all or st.st_size <= HASH_LIMIT:
                h = sha256(p)
                n_hashed += 1
            f.write(f"{p.relative_to(ROOT).as_posix()}\t{st.st_size}\t{h}\n")
            n_files += 1
            n_bytes += st.st_size

    g = git_info()
    (out / "git.json").write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")

    mem_dirs = find_auto_memory()
    if mem_dirs:
        for d in mem_dirs:
            shutil.copytree(d, out / "auto_memory" / d.parent.name, dirs_exist_ok=True)
        files = sorted((out / "auto_memory").rglob("*.md"))
        mem_note = f"Backed up {len(files)} files to auto_memory/:\n" + "\n".join(f"  - {f.relative_to(out).as_posix()}" for f in files)
    else:
        mem_note = ("Auto-memory directory not found. Run /memory in Claude Code to see its location, "
                    "and copy it into auto_memory/ in this folder by hand if needed.")

    hits = scan_abs_paths([str(ROOT), str(Path.home())])

    lines = [
        f"# Departure check {dev['time']}",
        f"- Device: {dev['hostname']} ({dev['system']}, {dev['machine']})",
        f"- Python: {dev['python']}; conda environment: {dev['conda_env'] or 'not active'}",
        f"- File manifest: {n_files} files, {n_bytes / 1e6:.1f} MB total; sha256 computed for {n_hashed}",
        f"- git: HEAD {(g['head'] or 'none')[:10]}, branch {g['branch']}, {g['research_snapshots']} hidden snapshots",
        f"- Uncommitted working-tree changes: {len((g['status_porcelain'] or '').splitlines())} (kept by a whole-folder copy)",
        "",
        "## Auto memory",
        mem_note,
        "",
        "## Absolute-path scan (src/ tests/ configs/ analysis/ sandbox/ spec/)",
    ]
    lines += [f"- ⚠ {h}" for h in hits[:100]] or ["- none found"]
    if len(hits) > 100:
        lines.append(f"- … {len(hits)} in total; first 100 shown")
    if problems:
        lines += ["", "## Problems"] + [f"- ⚠ {p}" for p in problems]
    lines += [
        "",
        "## Copying",
        "- Close Claude Code before copying, so no files change mid-copy.",
        "- The hidden folders .git and .claude must be included. Safest: pack into one archive from the project's parent directory:",
        f"  `tar -cf {ROOT.name}.tar {ROOT.name}`  (use -czf to compress if the data is mostly text)",
        f"  and extract on the new device: `tar -xf {ROOT.name}.tar -C <target dir>`",
        "- Don't copy the bare folder onto FAT32/exFAT drives, and don't sync .git through cloud drives.",
        "- The conda environment is not in the project folder; recreate it on the new device from environment.yml in this folder.",
        "- Keep the old copy until the arrival check passes.",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nWritten to {out.relative_to(ROOT).as_posix()}/")


# ---------------- arrive ----------------
def arrive(a):
    if a.source:
        src = (ROOT / a.source) if not Path(a.source).is_absolute() else Path(a.source)
    else:
        cands = sorted(HANDOFF.glob("*_depart")) if HANDOFF.exists() else []
        if not cands:
            sys.exit("No departure record (*_depart) under handoff/.")
        src = cands[-1]
    old_dev = json.loads((src / "device.json").read_text(encoding="utf-8"))
    old_git = json.loads((src / "git.json").read_text(encoding="utf-8"))
    dev = device_info()
    warn, ok = [], []

    # device
    dev_lines = [f"- Departed: {old_dev['hostname']} ({old_dev['system']}), {old_dev['time']}",
                 f"- Now: {dev['hostname']} ({dev['system']})"]
    if old_dev["python"] != dev["python"]:
        warn.append(f"Different Python version: {old_dev['python']} at departure, {dev['python']} now")

    # file manifest
    missing, size_diff, hash_diff = [], [], []
    manifest = (src / "manifest.tsv").read_text(encoding="utf-8").splitlines()[1:]
    recorded = set()
    for line in manifest:
        rel, size, h = line.split("\t")
        recorded.add(rel)
        p = ROOT / rel
        if not p.exists():
            missing.append(rel)
        elif p.stat().st_size != int(size):
            size_diff.append(rel)
        elif h != "-" and sha256(p) != h:
            hash_diff.append(rel)
    extra = [p.relative_to(ROOT).as_posix() for p in iter_files() if p.relative_to(ROOT).as_posix() not in recorded]
    if missing:
        warn.append(f"{len(missing)} files missing: " + ", ".join(missing[:20]) + (" …" if len(missing) > 20 else ""))
    if size_diff:
        warn.append(f"{len(size_diff)} files differ in size: " + ", ".join(size_diff[:20]))
    if hash_diff:
        warn.append(f"{len(hash_diff)} files differ in content (sha256): " + ", ".join(hash_diff[:20]))
    if not (missing or size_diff or hash_diff):
        ok.append(f"File manifest matches: all {len(manifest)} files present with matching sizes and checksums")
    if extra:
        ok.append(f"{len(extra)} files added since departure (not necessarily a problem): " + ", ".join(extra[:10]) + (" …" if len(extra) > 10 else ""))

    # git
    code, _, err = run(["git", "fsck", "--no-progress", "--no-dangling"], cwd=ROOT)
    if code == 0:
        ok.append("git repository intact (git fsck passed)")
    else:
        warn.append(f"git fsck reported errors: {err.strip()[:300]}")
    g = git_info()
    for key, label in [("head", "HEAD"), ("branch", "Branch"), ("index_tree", "Staging area"), ("research_snapshots", "Number of hidden snapshots")]:
        if old_git.get(key) != g.get(key):
            warn.append(f"{label} differs from departure: {old_git.get(key)} → {g.get(key)}")
    if all(old_git.get(k) == g.get(k) for k in ("head", "branch", "index_tree", "research_snapshots")):
        ok.append("git state matches: HEAD, branch, staging area (reviewed content), and hidden snapshots are the same as at departure")

    # environment
    env_lines = [f"- Current Python: {sys.executable}; conda environment: {dev['conda_env'] or 'not active'}"]
    if old_dev.get("conda_env"):
        code, out, _ = run(["conda", "env", "list"])
        if code != 0:
            warn.append("conda not detected.")
        elif not re.search(rf"^{re.escape(old_dev['conda_env'])}\s", out, re.M):
            warn.append(f"conda environment '{old_dev['conda_env']}' does not exist. It can be recreated from "
                        f"{src.relative_to(ROOT).as_posix()}/environment.yml (run after your approval).")
    old_pkgs = parse_freeze((src / "pip_freeze.txt").read_text(encoding="utf-8") if (src / "pip_freeze.txt").exists() else "")
    new_pkgs = parse_freeze(pip_freeze())
    miss_p = sorted(set(old_pkgs) - set(new_pkgs))
    diff_p = sorted(k for k in set(old_pkgs) & set(new_pkgs) if old_pkgs[k] != new_pkgs[k])
    extra_p = sorted(set(new_pkgs) - set(old_pkgs))
    if miss_p:
        warn.append(f"{len(miss_p)} packages missing: " + ", ".join(miss_p[:30]))
    if diff_p:
        warn.append(f"{len(diff_p)} packages at different versions: " + ", ".join(f"{k} {old_pkgs[k]}→{new_pkgs[k]}" for k in diff_p[:30]))
    if extra_p:
        env_lines.append(f"- {len(extra_p)} extra packages (usually harmless): " + ", ".join(extra_p[:15]))
    if old_pkgs and not (miss_p or diff_p):
        ok.append(f"pip packages match ({len(old_pkgs)})")

    # hook
    py3 = shutil.which("python3")
    hook = ROOT / ".claude" / "hooks" / "protect_paths.py"
    if not py3:
        warn.append("python3 command not found; the directory protection hook cannot run.")
    elif hook.exists():
        test = json.dumps({"tool_name": "Write", "tool_input": {"file_path": str(ROOT / "data" / "_handoff_test")}, "cwd": str(ROOT)})
        r = subprocess.run([py3, str(hook)], input=test, capture_output=True, text=True)
        if '"deny"' in r.stdout:
            ok.append("Directory protection hook runs (write to data/ denied)")
        else:
            warn.append(f"Directory protection hook test gave an unexpected result: {(r.stdout or r.stderr).strip()[:200]}")

    # absolute paths
    hits = scan_abs_paths([old_dev.get("project_path"), old_dev.get("home")])
    if hits:
        warn.append(f"{len(hits)} absolute paths (may point to the old device): " + "; ".join(hits[:10]))

    # auto memory
    mem = sorted((src / "auto_memory").rglob("*.md")) if (src / "auto_memory").exists() else []
    mem_line = (f"Auto-memory backup from the old device: {len(mem)} files in {src.relative_to(ROOT).as_posix()}/auto_memory/. "
                "Auto memory on this device is empty." if mem else "No auto-memory backup was made at departure.")

    out = HANDOFF / f"{stamp().strftime('%Y-%m-%d_%H%M%S')}_arrive"
    out.mkdir(parents=True, exist_ok=True)
    lines = [f"# Arrival check {dev['time']}", f"Compared with: {src.relative_to(ROOT).as_posix()}", "", "## Device"] + dev_lines
    lines += ["", "## ⚠ Needs attention"] + ([f"- {w}" for w in warn] or ["- none"])
    lines += ["", "## ✓ OK"] + [f"- {o}" for o in ok]
    lines += ["", "## Environment"] + env_lines + ["", "## Auto memory", mem_line]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nWritten to {out.relative_to(ROOT).as_posix()}/report.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("depart"); d.add_argument("--hash-all", action="store_true")
    r = sub.add_parser("arrive"); r.add_argument("--from", dest="source")
    a = ap.parse_args()
    depart(a) if a.cmd == "depart" else arrive(a)


if __name__ == "__main__":
    main()

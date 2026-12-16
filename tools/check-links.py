#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Skill link doctor: verify every consumer points at the same repo directory.

Usage:
    python tools/check-links.py                        # read sync.env
    python tools/check-links.py --repo ~/skill-sync \
        --target "C:\\path\\to\\user_skills" \
        --target "C:\\path\\to\\.workbuddy\\skills" \
        --target "C:\\path\\to\\.dsh\\skills"
    python tools/check-links.py --fix                  # repair

Checks per target:
    missing    repo has skills/<name>, target has nothing
    wrong      link exists but points somewhere else
    broken     link points to a path that no longer exists
    real dir   a plain directory sits where a link should be (will fork)
    stale      link exists but repo has no such skill

Exit code 0 = healthy, 1 = problems found (or left unfixed).
"""
import argparse
import os
import stat
import subprocess
import sys
from pathlib import Path

SKIP_NAMES = {"_skillhub_meta.json"}


def is_link(p: Path) -> bool:
    if os.path.islink(p):
        return True
    isjunction = getattr(os.path, "isjunction", None)
    if isjunction and isjunction(p):
        return True
    if os.name == "nt":  # Python < 3.12 没有 os.path.isjunction，用 reparse point 属性判断
        try:
            return bool(os.lstat(p).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except OSError:
            return False
    return False


def target_of(p: Path) -> Path:
    try:
        raw = os.readlink(p)
    except OSError:
        return Path("")
    raw = raw.replace("\\\\?\\", "")
    q = Path(raw)
    return q if q.is_absolute() else (p.parent / q)


def make_link(link: Path, target: Path) -> str:
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        link.symlink_to(target, target_is_directory=True)
        return "symlink"
    except OSError:
        if os.name != "nt":
            raise
        r = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True, text=True, encoding="gbk", errors="replace",
        )
        if r.returncode != 0:
            raise OSError((r.stderr or r.stdout).strip())
        return "junction"


def drop_link(p: Path):
    try:
        p.unlink()
    except OSError:
        p.rmdir()


def load_env(repo_hint: Path):
    """Read REPO / SKILL_DIR from sync.env next to this repo (optional)."""
    repo, targets = repo_hint, []
    env = repo_hint / "sync.env"
    if not env.is_file():
        return repo, targets
    for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip().strip('"').strip("'")
        v = os.path.expandvars(v.replace("$HOME", str(Path.home())))
        v = os.path.expanduser(v)
        if k.strip() == "REPO" and v:
            repo = Path(v)
        elif k.strip() == "SKILL_DIR" and v:
            targets.append(Path(v))
    return repo, targets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", help="repo root (contains skills/)")
    ap.add_argument("--target", action="append", default=[],
                    help="consumer skill dir; repeatable")
    ap.add_argument("--fix", action="store_true", help="repair what can be repaired")
    args = ap.parse_args()

    repo_hint = Path(args.repo).expanduser() if args.repo else Path(__file__).resolve().parents[1]
    repo, env_targets = load_env(repo_hint)
    if args.repo:
        repo = Path(args.repo).expanduser()
    skills_dir = repo / "skills"
    targets = [Path(t).expanduser() for t in args.target] or env_targets

    if not skills_dir.is_dir():
        print(f"ERROR: {skills_dir} not found")
        return 1
    if not targets:
        print("ERROR: no target dirs. Pass --target or create sync.env")
        return 1

    names = {p.name: p for p in skills_dir.iterdir()
             if p.is_dir() and not is_link(p) and p.name not in SKIP_NAMES}
    print(f"repo: {skills_dir}  ({len(names)} skills)")

    problems, fixed = [], []
    for root in targets:
        print(f"\n== {root}")
        if not root.is_dir():
            problems.append(f"{root}: target dir missing")
            print("   ✗ target dir missing")
            continue
        entries = {p.name: p for p in root.iterdir()}

        for name in sorted(names):
            p = entries.get(name)
            if p is None:
                problems.append(f"{name}: missing")
                print(f"   ✗ missing   {name}")
                if args.fix:
                    k = make_link(root / name, names[name])
                    fixed.append(f"created {k} {name}")
                    print(f"     -> created {k}")
                continue
            if is_link(p):
                t = target_of(p)
                if t.exists() and t.resolve() == names[name].resolve():
                    print(f"   ok  {name}")
                else:
                    problems.append(f"{name}: wrong target -> {t}")
                    print(f"   ✗ wrong     {name} -> {t}")
                    if args.fix:
                        drop_link(p)
                        k = make_link(p, names[name])
                        fixed.append(f"rebuilt {k} {name}")
                        print(f"     -> rebuilt {k}")
            else:
                problems.append(f"{name}: real dir (will fork)")
                print(f"   ✗ real dir  {name}")

        for name, p in sorted(entries.items()):
            if name in names or name in SKIP_NAMES or not is_link(p):
                continue
            t = target_of(p)
            bad = (not t.exists()) or (name not in names)
            if bad:
                tag = "broken" if not t.exists() else "stale"
                problems.append(f"{name}: {tag}")
                print(f"   ✗ {tag:<7} {name} -> {t}")
                if args.fix:
                    drop_link(p)
                    fixed.append(f"removed {tag} {name}")
                    print("     -> removed")

    print("\n" + "-" * 46)
    for f in fixed:
        print(f"fixed: {f}")
    if problems and not args.fix:
        print(f"{len(problems)} problem(s). Re-run with --fix.")
        return 1
    print("healthy" if not problems else f"{len(problems)} problem(s) handled")
    return 0


if __name__ == "__main__":
    sys.exit(main())

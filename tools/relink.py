#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Convert real skill folders into links pointing at the repo — without deleting data.

This handles the case check-links.py reports as "real dir (will fork)":
the client created a plain folder where a link should be.

Safety model:
  * dry-run by default; nothing changes without --apply
  * a real folder is only touched when its contents are byte-identical to repo/skills/<name>
  * folders that differ, or have no repo counterpart, are skipped and reported
  * the real folder is RENAMED to <name>.bak-<timestamp>, never deleted
  * backups stay on disk until you remove them (or pass --clean)

Usage:
    python tools/relink.py                         # read sync.env, dry-run
    python tools/relink.py --apply                 # do it
    python tools/relink.py --repo ~/skill-sync --target "C:\\path\\to\\user_skills" --apply
    python tools/relink.py --clean                 # delete leftover .bak-* copies only

Exit code 0 = all good, 1 = something needs a human decision.
"""
import argparse
import datetime
import hashlib
import os
import subprocess
import sys
from pathlib import Path

IGNORE = {"_skillhub_meta.json", ".DS_Store"}


def is_link(p: Path) -> bool:
    if os.path.islink(p):
        return True
    isjunction = getattr(os.path, "isjunction", None)
    return bool(isjunction and isjunction(p))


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


def tree_sig(d: Path):
    """Map relative path -> md5. Returns None if any file cannot be read."""
    sig = {}
    try:
        for p in d.rglob("*"):
            if p.is_file() and p.name not in IGNORE:
                sig[p.relative_to(d).as_posix()] = hashlib.md5(p.read_bytes()).hexdigest()
    except OSError:
        return None
    return sig


def load_env(repo_hint: Path):
    repo, targets = repo_hint, []
    env = repo_hint / "sync.env"
    if not env.is_file():
        return repo, targets
    for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = os.path.expanduser(os.path.expandvars(v.strip().strip('"').strip("'")))
        if k.strip() == "REPO" and v:
            repo = Path(v)
        elif k.strip() == "SKILL_DIR" and v:
            targets.append(Path(v))
    return repo, targets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo")
    ap.add_argument("--target", action="append", default=[])
    ap.add_argument("--apply", action="store_true", help="actually convert (default: dry-run)")
    ap.add_argument("--clean", action="store_true", help="delete leftover .bak-* copies")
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

    repo_names = {p.name: p for p in skills_dir.iterdir() if p.is_dir() and not is_link(p)}
    stamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    converted, skipped, backups = [], [], []

    for root in targets:
        print(f"\n== {root}")
        if not root.is_dir():
            print("   (target dir missing, skipped)")
            continue
        for p in sorted(root.iterdir()):
            if is_link(p) or not p.is_dir():
                continue
            name = p.name
            if ".bak-" in name:
                continue
            want = repo_names.get(name)
            if want is None:
                skipped.append(f"{name}: no counterpart in repo (run adopt first)")
                print(f"   = {name}: not in repo, left alone")
                continue
            a, b = tree_sig(want), tree_sig(p)
            if a is None or b is None:
                skipped.append(f"{name}: unreadable, needs a human")
                print(f"   ? {name}: unreadable, skipped")
                continue
            if a != b:
                only_repo = sorted(set(a) - set(b))[:3]
                only_dir = sorted(set(b) - set(a))[:3]
                changed = [k for k in set(a) & set(b) if a[k] != b[k]][:3]
                skipped.append(f"{name}: differs from repo")
                print(f"   ! {name}: contents differ, skipped")
                if only_repo:
                    print(f"       only in repo: {only_repo}")
                if only_dir:
                    print(f"       only in folder: {only_dir}")
                if changed:
                    print(f"       changed: {changed}")
                continue
            bak = p.with_name(f"{name}.bak-{stamp}")
            print(f"   ok {name}: identical -> convert")
            converted.append((p, want, bak))

    print("\n" + "-" * 46)
    print(f"convertible: {len(converted)}   skipped: {len(skipped)}")

    if args.clean:
        removed = 0
        for root in targets:
            if not root.is_dir():
                continue
            for p in root.iterdir():
                if ".bak-" in p.name and p.is_dir() and not is_link(p):
                    for f in sorted(p.rglob("*"), reverse=True):
                        if f.is_file():
                            f.unlink()
                    for d in sorted([x for x in p.rglob("*") if x.is_dir()], reverse=True):
                        d.rmdir()
                    p.rmdir()
                    removed += 1
                    print(f"   cleaned {p.name}")
        print(f"backups removed: {removed}")
        return 0

    if not args.apply:
        print("dry-run: nothing changed. Re-run with --apply.")
        return 1 if skipped else 0

    failed = 0
    for p, want, bak in converted:
        try:
            p.rename(bak)
        except OSError as e:
            print(f"   x {p.name}: rename failed ({e})")
            failed += 1
            continue
        try:
            kind = make_link(p, want)
        except OSError as e:
            print(f"   x {p.name}: link failed ({e}); restoring backup")
            bak.rename(p)
            failed += 1
            continue
        if p.resolve() != want.resolve():
            print(f"   x {p.name}: link points elsewhere; restoring backup")
            p.unlink()
            bak.rename(p)
            failed += 1
            continue
        backups.append(bak)
        print(f"   + {p.name}: {kind} created, backup -> {bak.name}")

    print("\nconverted:", len(backups), " failed:", failed)
    if backups:
        print("Backups kept on purpose. Verify the clients, then remove them:")
        print("   python tools/relink.py --clean")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

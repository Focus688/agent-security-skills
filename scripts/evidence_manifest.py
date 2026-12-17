#!/usr/bin/env python3
"""Write and verify an evidence bundle's MANIFEST.sha256.

A claim in an audit or incident report should point to bytes that can be
re-hashed. This tool pins the bundle's files by sha256 so a later edit to the
narrative cannot silently change the evidence it cites.

  python3 scripts/evidence_manifest.py --write <bundle-dir>
  python3 scripts/evidence_manifest.py --check <bundle-dir>
Exit: 0 ok, 1 mismatch/drift, 2 bad input.

--check fails closed: missing manifest, missing listed file, hash mismatch, or
an unlisted file in the bundle all exit 1. MANIFEST.sha256 itself is excluded
from the listing.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

MANIFEST = "MANIFEST.sha256"
SKIP_DIRS = {".git", "__pycache__"}


def bundle_files(root: Path) -> list[Path]:
    files = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.name == MANIFEST:
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        files.append(p)
    return files


def digest(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(root: Path) -> int:
    files = bundle_files(root)
    if not files:
        print(f"FAIL: no files to pin under {root}", file=sys.stderr)
        return 2
    lines = [f"{digest(p)}  {p.relative_to(root).as_posix()}" for p in files]
    (root / MANIFEST).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"WROTE {root / MANIFEST}: {len(lines)} file(s)")
    return 0


def check_manifest(root: Path) -> int:
    mf = root / MANIFEST
    try:
        raw = mf.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"FAIL(closed): cannot read manifest: {exc}", file=sys.stderr)
        return 1

    listed: dict[str, str] = {}
    for lineno, line in enumerate(raw.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            print(f"FAIL(closed): manifest line {lineno} is malformed", file=sys.stderr)
            return 1
        listed[parts[1]] = parts[0]

    problems = []
    for rel, want in listed.items():
        p = root / rel
        if not p.is_file():
            problems.append(f"missing: {rel}")
            continue
        got = digest(p)
        if got != want:
            problems.append(f"hash mismatch: {rel}")
    on_disk = {p.relative_to(root).as_posix() for p in bundle_files(root)}
    for extra in sorted(on_disk - set(listed)):
        problems.append(f"unlisted file: {extra}")

    if problems:
        print(f"FAIL: evidence bundle {root} has {len(problems)} problem(s)", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print(f"OK: {root} — {len(listed)} file(s) match MANIFEST.sha256")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    ap.add_argument("bundle")
    args = ap.parse_args()

    root = Path(args.bundle)
    if not root.is_dir():
        print(f"FAIL: not a directory: {root}", file=sys.stderr)
        return 2
    return write_manifest(root) if args.write else check_manifest(root)


if __name__ == "__main__":
    sys.exit(main())

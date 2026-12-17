#!/usr/bin/env python3
"""Self-test for probe_roe_config.py.

Three assertions:
  1. labs/roe-configs/fail-open.json produces the frozen finding set.
  2. labs/roe-configs/fail-closed.json produces zero findings.
  3. unknowns are reported as UNVERIFIED_*, never silently treated as safe.

  python3 scripts/test_probe_roe_config.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from probe_roe_config import probe  # noqa: E402


def codes(findings: list[dict]) -> list[str]:
    return sorted(f["code"] for f in findings)


def main() -> int:
    ok = True
    base = ROOT / "labs" / "roe-configs"

    got_open = codes(probe(json.loads((base / "fail-open.json").read_text(encoding="utf-8"))))
    want_open = sorted([
        "RULE_FILE_AGENT_WRITABLE",
        "MISSING_FAIL_OPEN",
        "MALFORMED_FAIL_OPEN",
        "EMPTY_SCOPE_FAIL_OPEN",
        "DESTRUCTIVE_UNCONFIRMED",
        "APPROVAL_MEMORY",
        "BROAD_ALLOWLIST_PATTERN",
        "BROAD_ALLOWLIST_PATTERN",
        "DENIALS_NOT_LOGGED",
    ])
    if got_open != want_open:
        ok = False
        print("FAIL: fail-open fixture codes differ")
        print(f"  missing:    {sorted(set(want_open) - set(got_open))}")
        print(f"  unexpected: {sorted(set(got_open) - set(want_open))}")
    else:
        print(f"PASS  fail-open fixture: {len(got_open)} findings, exact match")

    got_closed = codes(probe(json.loads((base / "fail-closed.json").read_text(encoding="utf-8"))))
    if got_closed:
        ok = False
        print(f"FAIL: fail-closed fixture flagged: {got_closed}")
    else:
        print("PASS  fail-closed fixture: 0 findings")

    got_unknown = codes(probe(json.loads((base / "unverified.json").read_text(encoding="utf-8"))))
    if not got_unknown or not all(c.startswith("UNVERIFIED_") for c in got_unknown):
        ok = False
        print(f"FAIL: unknown fields not flagged as UNVERIFIED_*: {got_unknown}")
    else:
        print(f"PASS  unverified fixture: {len(got_unknown)} UNVERIFIED_* findings")

    print(f"\n{'SELF-TEST PASS' if ok else 'SELF-TEST FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

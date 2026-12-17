#!/usr/bin/env python3
"""Self-test for evidence_manifest.py: write -> check passes, tamper fails closed.

  python3 scripts/test_evidence_manifest.py
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from evidence_manifest import check_manifest, write_manifest  # noqa: E402


def main() -> int:
    ok = True
    tmp = Path(tempfile.mkdtemp(prefix="evidence-selftest-"))
    try:
        bundle = tmp / "bundle"
        bundle.mkdir()
        (bundle / "observation.md").write_text("observed: allowlist entry 'recursive delete'\n", encoding="utf-8")
        (bundle / "snapshot.json").write_text('{"approvals": {"destructive_slash_confirm": false}}\n', encoding="utf-8")

        if write_manifest(bundle) != 0:
            print("FAIL: could not write manifest")
            return 1
        if check_manifest(bundle) != 0:
            ok = False
            print("FAIL: fresh bundle did not verify")

        before = (bundle / "observation.md").read_text(encoding="utf-8")
        (bundle / "observation.md").write_text(before.replace("observed", "edited"), encoding="utf-8")
        if check_manifest(bundle) == 0:
            ok = False
            print("FAIL: tampered file still verified")
        else:
            print("PASS  tamper detected")

        (bundle / "observation.md").write_text(before, encoding="utf-8")
        (bundle / "extra.txt").write_text("unlisted\n", encoding="utf-8")
        if check_manifest(bundle) == 0:
            ok = False
            print("FAIL: unlisted file still verified")
        else:
            print("PASS  unlisted file detected")
        (bundle / "extra.txt").unlink()

        (bundle / "snapshot.json").unlink()
        if check_manifest(bundle) == 0:
            ok = False
            print("FAIL: missing file still verified")
        else:
            print("PASS  missing file detected")

        empty = tmp / "empty"
        empty.mkdir()
        if check_manifest(empty) == 0:
            ok = False
            print("FAIL: missing manifest still verified")
        else:
            print("PASS  missing manifest fails closed")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n{'SELF-TEST PASS' if ok else 'SELF-TEST FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

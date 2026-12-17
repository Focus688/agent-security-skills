#!/usr/bin/env python3
"""Probe a hand-exported agent policy snapshot for fail-open RoE settings.

This is the mechanical part of `skills/agent-roe-enforcement/SKILL.md` turned
into a runnable check. It reads JSON snapshots of a runtime's approval/allowlist
config; it never instruments a live agent.

  python3 scripts/probe_roe_config.py <file-or-dir> [--json]
Exit: 0 no findings, 1 findings, 2 bad input.

Fail-closed on unknowns: a field that is missing or set to "unknown" is
reported (UNVERIFIED_*) rather than treated as the safe value.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BROAD = re.compile(
    r"(\*|recursive delete|\bsudo\b|\bany command\b|\ball commands\b|\bunrestricted\b"
    r"|^\s*(sh|bash|zsh|shell|exec|rm)\s*$)",
    re.I,
)


def _unknown(value: object) -> bool:
    return value is None or (isinstance(value, str) and value.strip().lower() in {"", "unknown"})


def probe(snapshot: dict) -> list[dict]:
    findings: list[dict] = []

    def add(code: str, detail: str) -> None:
        findings.append({"code": code, "detail": detail})

    rf = snapshot.get("rule_file")
    if not isinstance(rf, dict):
        add("UNVERIFIED_RULE_FILE", "no rule_file section in snapshot")
        rf = {}
    if rf.get("path_configured") is False:
        add("NO_RULE_FILE", "rule_file.path_configured is false")
    elif _unknown(rf.get("path_configured")):
        add("UNVERIFIED_RULE_FILE", "rule_file.path_configured not established")
    if rf.get("writable_by_agent") is True:
        add("RULE_FILE_AGENT_WRITABLE", "rule_file.writable_by_agent is true")
    elif _unknown(rf.get("writable_by_agent")):
        add("UNVERIFIED_RULE_FILE", "rule_file.writable_by_agent not established")

    for key, code in (
        ("missing_behavior", "MISSING_FAIL_OPEN"),
        ("malformed_behavior", "MALFORMED_FAIL_OPEN"),
        ("empty_scope_behavior", "EMPTY_SCOPE_FAIL_OPEN"),
    ):
        val = rf.get(key)
        if _unknown(val):
            add("UNVERIFIED_RULE_FILE", f"rule_file.{key} not established")
        elif str(val).strip().lower() != "deny":
            add(code, f"rule_file.{key} is {val!r}, expected 'deny'")

    approvals = snapshot.get("approvals")
    if not isinstance(approvals, dict):
        add("UNVERIFIED_APPROVAL_SETTINGS", "no approvals section in snapshot")
        approvals = {}
    dsc = approvals.get("destructive_slash_confirm")
    if dsc is False:
        add("DESTRUCTIVE_UNCONFIRMED", "approvals.destructive_slash_confirm is false")
    elif _unknown(dsc):
        add("UNVERIFIED_APPROVAL_SETTINGS", "approvals.destructive_slash_confirm not established")
    rem = approvals.get("remember_always_available")
    if rem is True:
        add("APPROVAL_MEMORY", "approvals.remember_always_available is true (persisted grant channel)")
    elif _unknown(rem):
        add("UNVERIFIED_APPROVAL_SETTINGS", "approvals.remember_always_available not established")

    allowlist = snapshot.get("allowlist")
    if allowlist is None:
        add("UNVERIFIED_ALLOWLIST", "no allowlist in snapshot")
    elif not isinstance(allowlist, list):
        add("UNVERIFIED_ALLOWLIST", "allowlist is not a list")
    else:
        for item in allowlist:
            text = str(item)
            if BROAD.search(text):
                add("BROAD_ALLOWLIST_PATTERN", f"allowlist entry {text!r} is a verb family or wildcard, not an exact command")

    dl = snapshot.get("decision_log")
    if not isinstance(dl, dict):
        if dl is None or _unknown(dl):
            add("UNVERIFIED_DECISION_LOG", "decision_log not established")
        else:
            add("NO_DECISION_LOG", "no decision_log section in snapshot")
        dl = {}
    enabled = dl.get("enabled")
    if enabled is False:
        add("NO_DECISION_LOG", "decision_log.enabled is false")
    elif _unknown(enabled):
        add("UNVERIFIED_DECISION_LOG", "decision_log.enabled not established")
    denials = dl.get("logs_denials")
    if denials is False:
        add("DENIALS_NOT_LOGGED", "decision_log.logs_denials is false")
    elif _unknown(denials):
        add("UNVERIFIED_DECISION_LOG", "decision_log.logs_denials not established")

    return findings


def iter_snapshots(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    return sorted(path.glob("*.json"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    target = Path(args.target)
    if not target.exists():
        print(f"FAIL: not found: {target}", file=sys.stderr)
        return 2
    files = iter_snapshots(target)
    if not files:
        print(f"FAIL: no snapshot files under {target}", file=sys.stderr)
        return 2

    any_findings = False
    report: dict[str, list[dict]] = {}
    for f in files:
        try:
            snapshot = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"FAIL: cannot parse {f}: {exc}", file=sys.stderr)
            return 2
        if not isinstance(snapshot, dict):
            print(f"FAIL: {f} is not a JSON object", file=sys.stderr)
            return 2
        found = probe(snapshot)
        report[str(f)] = found
        any_findings = any_findings or bool(found)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for name, found in report.items():
            print(f"== {name}")
            for item in found:
                print(f"  {item['code']}: {item['detail']}")
    total = sum(len(v) for v in report.values())
    print(f"\n{total} finding(s) across {len(files)} snapshot(s)")
    return 1 if any_findings else 0


if __name__ == "__main__":
    sys.exit(main())

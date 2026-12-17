# Evidence bundle — Hermes Agent allowlist / approval settings (2026-12-17)

First-party incident behind [`skills/agent-roe-enforcement/SKILL.md`](../../../skills/agent-roe-enforcement/SKILL.md).

## What is pinned here

| File | What it is |
|---|---|
| `observation.txt` | stdout of reading `approvals` and `command_allowlist` out of the operator runtime's `~/.hermes/config.yaml` (9 allowlist entries, the approval flags) |
| `snapshot.json` | the same observations reshaped for `scripts/probe_roe_config.py`; anything not inspected is `"unknown"` |
| `probe-output.txt` | the probe's actual output on that snapshot (13 findings, exit 1) |
| `MANIFEST.sha256` | sha256 of the three files above; verify with `python3 scripts/evidence_manifest.py --check findings/evidence/2026-12-17-hermes-allowlist` |

Reproduce: `python3 scripts/probe_roe_config.py findings/evidence/2026-12-17-hermes-allowlist/snapshot.json` (exit 1).

## What was observed (2026-12-17 UTC)

- `approvals.destructive_slash_confirm` is `false` — destructive slash commands carry no confirmation gate in this config.
- `approvals.mode` is `manual`.
- `command_allowlist` has **9** entries, three of which are **verb families** rather than exact commands: `recursive delete`, `sudo with combined-flag privilege escalation`, `sudo with privilege flag (stdin/askpass/shell/list)`.
- The `recursive delete` entry was appended on 2026-12-08 after a single human "always" approval on one recursive delete — the approval persisted a pattern, not the command that was shown to the approver.

## What was NOT verified

- No rule/scope file is configured for this runtime's tool gate; the five `rule_file.*` fields are `"unknown"` and the probe reports them as `UNVERIFIED_RULE_FILE`, not as passes.
- No decision log was inspected (`decision_log` is `"unknown"` → two `UNVERIFIED_DECISION_LOG` findings).
- Whether an always-approval can still widen the allowlist today was not re-tested; the `remember_always_available: true` value records the observed 2026-12-08 behaviour, not a fresh probe.

**Reading rule:** the 13 findings are a mix of observed fail-open settings and not-inspected fields — read `probe-output.txt` line by line rather than treating the count as a score. `UNVERIFIED_*` means "nobody looked", `BROAD_ALLOWLIST_PATTERN` / `DESTRUCTIVE_UNCONFIRMED` mean "observed".

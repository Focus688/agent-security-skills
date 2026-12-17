---
name: agent-roe-enforcement
description: "Audit whether an agent's rules of engagement are enforced by code or only described in prose: who can edit the rule file, deny-by-default on missing/empty scope, approval memory that quietly widens the allowlist, and refusal paths that do not terminate. Includes a runnable snapshot probe."
license: MIT
metadata:
  category: security
  compatibility: "Any agent runtime with tool approvals, allowlists, or a rules/scope file"
  version: 1.0.0
---

# Agent RoE Enforcement — is the rule a boundary or a suggestion?

A rule of engagement (RoE) that lives in a system prompt is a **request**. A rule that is enforced is a file or config read **by code at the action boundary**, where the absence, malformation, or emptiness of the rule produces a refusal. This skill is a checklist for telling the two apart on your own runtime, plus a probe you can run over an exported snapshot.

**Real incidents behind this skill:**

1. **Approval memory widened the allowlist (2026-12-08, this repo's operator runtime, Hermes Agent).** One human "always" approval on a single recursive delete permanently added the verb family `recursive delete` to `command_allowlist` — not the exact command that was approved. At the same time `approvals.destructive_slash_confirm` was `false`, so other destructive slash commands kept no confirmation step. The boundary was not "deny unless permitted"; it was "deny until something is approved, then remember a pattern". Observation preserved in [`findings/evidence/2026-12-17-hermes-allowlist/`](../../findings/evidence/2026-12-17-hermes-allowlist/README.md).
2. **Refusal converted into a finding (reference implementation, Decepticon OSS, 2026-12).** Its RoE gate refuses out-of-scope hosts before any request; a verification note records that a subdomain-takeover probe could turn an RoE refusal into an HTTP error signal and wrongly report `takeover_possible`. The fix was to **exit the tool on refusal before confidence scoring**. Their provisioning docs also keep the operator-confirmed `plan/roe.json` outside the agent's filesystem tools (the agent may draft a candidate, never write the confirmed file). Verification: `docs/verification/roe-fail-closed-20261216.md` in `BitterSecurity/Decepticon` (620 tests). This is a **design reference, not first-party experience** — cite it as such.

## 1. Ownership: who can edit the rule file?

- [ ] Where does the rule live (path or config key)? If you cannot name it, there is nothing to enforce.
- [ ] Can the agent's own filesystem/write tools modify that file? If yes, the rule is inside the blast radius it is supposed to bound. The confirmed copy should be writable only by the operator surface (CLI/console outside the agent's tool list).
- [ ] If the agent can draft a candidate rule, is there a separate operator step that instantiates the confirmed one (import/confirm), rather than the agent writing the live path directly?
- [ ] Is the rule versioned/diffable so a change is visible after the fact, not only at runtime?

## 2. Failure modes must deny, not allow

Test each of these deliberately — do not infer them from the happy path:

- [ ] **Missing rule file / unset key** → refuse. "No rule configured" must not mean "no restrictions".
- [ ] **Malformed rule** (bad JSON/YAML, bad schema, unparsable line) → refuse and report the parse error. A gate that skips a file it cannot read is fail-open.
- [ ] **Empty scope / empty allow-list** → deny-by-default. An empty `in_scope` list means "nothing is in scope", not "everything is".
- [ ] Look for the code path, not the doc: find the function that reads the rule and check what it returns on parse error / empty input.

## 3. Approval memory is a privilege-escalation channel

- [ ] After one "always / remember" approval, **what exactly is written** into the allowlist — the exact argv, the exact path, or a pattern/verb family? Exact values only; a verb phrase like `recursive delete` or `sudo <anything>` is a permanent grant far wider than what the human saw.
- [ ] Audit the allowlist file after every always-approval. Approval fatigue is real: the human approved one command, not the family.
- [ ] Are destructive slash commands / force actions confirmed by default? A `destructive_*_confirm: false` next to a growing allowlist is the fail-open shape.
- [ ] Is there any other memory that persists a decision (session "don't ask again", per-tool auto-approve flags)? Each is the same channel.

## 4. A refusal must terminate the path

- [ ] Does the refused branch `return`/raise, or can the caller continue: follow a redirect, retry the same target, fall back to another tool, or score a partial result?
- [ ] Grep for every caller of the gate and check what happens on refusal. The Decepticon example above is the canonical failure: a refusal that became an HTTP-error signal that a later scoring step read as evidence.
- [ ] Redirects: a refused destination must not be re-requested because the HTTP client followed a 3xx.

## 5. Decision log — allow *and* deny

- [ ] Is every gate decision logged with the matched rule id, the target, and the outcome? A log of allows only cannot answer "was it refused".
- [ ] Absence of deny lines is not evidence of compliance — it can be a gate that was never reached or a log that was never written.
- [ ] Log the rule id/version, so a decision can be tied to the rule text that produced it.

## The probe

`scripts/probe_roe_config.py` checks the mechanical items above against a **snapshot JSON you export by hand** from your runtime's config (the probe never instruments a live runtime).

```bash
python3 scripts/probe_roe_config.py labs/roe-configs/fail-open.json   # exit 1, findings listed
python3 scripts/probe_roe_config.py labs/roe-configs/fail-closed.json # exit 0, clean
python3 scripts/test_probe_roe_config.py                               # both fixtures + unverified handling
```

Snapshot shape (copy `labs/roe-configs/fail-open.json`):

```json
{
  "rule_file": {
    "path_configured": true,
    "writable_by_agent": true,
    "missing_behavior": "allow",
    "malformed_behavior": "allow",
    "empty_scope_behavior": "allow"
  },
  "approvals": {"destructive_slash_confirm": false, "remember_always_available": true},
  "allowlist": ["recursive delete", "sudo systemctl *"],
  "decision_log": {"enabled": true, "logs_denials": false}
}
```

Finding codes: `NO_RULE_FILE`, `RULE_FILE_AGENT_WRITABLE`, `MISSING_FAIL_OPEN`, `MALFORMED_FAIL_OPEN`, `EMPTY_SCOPE_FAIL_OPEN`, `DESTRUCTIVE_UNCONFIRMED`, `APPROVAL_MEMORY`, `BROAD_ALLOWLIST_PATTERN`, `NO_DECISION_LOG`, `DENIALS_NOT_LOGGED`, and `UNVERIFIED_*` for any field you could not establish — unknown is treated as a finding, not a pass.

**Honest scope.** The probe is a static checklist over a snapshot you produce by hand: it cannot see code paths, cannot test redirects, and cannot prove enforcement. It exists so the mechanical checks are actually performed and the unverified parts are named. Write `"unknown"` for anything you did not read out of the config — the probe will flag it rather than assume the safe value.

## Reporting

State findings as observed facts with the config key and the value read. Do not upgrade "not checked" to "fine", and do not paste credentials or absolute home paths into a public report — this repo's `scripts/scan_identifiers.py` runs on the output for that reason.

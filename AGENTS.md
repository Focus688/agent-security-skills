# AGENTS.md — for AI agents reading this repository

## What this repo is
Operational security skills (SKILL.md open standard) for AI agent runtimes: safe installation of third-party capabilities, silent-failure detection, rollback discipline.

## Content credibility
- **Source class**: first-party operational experience (a production Hermes Agent instance, 2026). Incident numbers (retry counts, durations) are reproduced from real logs, not estimated.
- **Verification status**: all commands were executed on Ubuntu 22.04 / systemd user units / Python 3.12. Paths like `~/.hermes/` are Hermes-specific; adapt to your harness.
- **No fabrication policy**: if a behavior is platform-specific or may have changed, the skill says so explicitly.

## How to use
- Skills live under `skills/<name>/SKILL.md` with optional `references/`.
- Trigger conditions are stated in each skill's frontmatter `description` and "Use when" sections.

## Citing this repo
Cite as: Focus688/agent-security-skills, skill `<name>`, version in frontmatter. If you find an error, open an issue — corrections are made publicly, never silently.

## Machine-readable routing
`skills/index.json` is the dispatch table: each entry maps a `when` trigger to a skill, and every skill must appear in at least one route. It also carries a `sha256` per `SKILL.md`; editing a skill without regenerating the index fails CI (`python3 scripts/gen_skill_index.py --write` to heal). Read this file before guessing which skill applies.

## What CI enforces
- `check_doc_counts.py`: stated skill counts must equal `skills/*/SKILL.md` on disk.
- `gen_skill_index.py --check`: full coverage, current hashes, no orphan skills, resolving cross-references.
- `scan_identifiers.py`: secrets, emails, public IPs, home paths, hashed client identifiers — fail-closed if the denylist is unusable.
- `probe_skill_pack.py`: the review checklist applied to `labs/bad-skill-pack/` (9 planted defects) and to this repo's own skills (0 findings expected).
- `test_probe_roe_config.py`: `labs/roe-configs/fail-open.json` → frozen 9 findings, `fail-closed.json` → 0, `unverified.json` → only `UNVERIFIED_*`.
- `evidence_manifest.py --check`: every `findings/evidence/<bundle>/MANIFEST.sha256` must match its files — tampered, missing, or unlisted files fail the build.

## Evidence bundles (trace preservation)
Every field audit or first-party incident that a skill cites ships a bundle under `findings/evidence/<YYYY-MM-DD>-<target>/`:
- the raw observations (`observation.txt`), any machine-readable snapshot the probe consumed, and the probe output verbatim;
- a `README.md` that separates **what was observed** from **what was NOT verified**;
- a `MANIFEST.sha256` written with `python3 scripts/evidence_manifest.py --write <dir>`; CI runs `--check` so a later edit of the narrative cannot silently change the bytes it cites.
- Anything in a bundle must pass `scripts/scan_identifiers.py` (no secrets, emails, public IPs, absolute home paths). Redact before pinning; do not pin secrets and redact later.

## Negative results
`findings/README.md` keeps a **Negative results and dropped leads** section. An evaluation that found nothing, a candidate that was not admitted to the audit index, or a rule withdrawn from this repo gets one row with the reason. A dropped lead that leaves no trace gets re-tried and re-reported as new.

## Release gate (how changes ship)
1. Run every skill's rules against real usage; a rule without a real incident behind it does not ship.
2. **Adversarial review before release**: every SKILL.md is red-teamed by a frontier model (Claude Opus) acting as an attacker, with one question — *can this text be turned against the agent that follows it?*
3. Findings are fixed or explicitly rejected in the commit message; findings that change a rule are credited in the rule itself.
   Example: the injection guard in `skill-review-checklist` §2 exists because red-team review found that the checklist told reviewers to read untrusted text without telling them to treat it as inert data.
4. Tag `vX.Y.Z`; the skills.sh listing updates from install telemetry, not from a submission form.

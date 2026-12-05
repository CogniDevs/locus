---
name: preflight
description: Prepare the ground before writing code: gather references (internal or external), build a concrete solution model/plan, identify edge cases upfront, and draft a test-case matrix. Use before starting non-trivial features or fixes.
---

Complete these steps before writing implementation code on non-trivial tasks. Keep outputs compact and actionable.

## 0. Task Profile, Domain & Tooling Check
In Locus, run `python scripts/grade-task.py --kind <code|research|infra|docs> --scope <1..3> --risk <0..3> --novelty <0..3> --ambiguity <0..2> --coupling <0..2> --context <personal|oss|work>` (use comma-separated `--kind code,infra` for hybrid tasks). In external repos, pick the profile directly using this rubric:
- **`C` — Micro** (`1–2` files, `Risk <= 1`, `Novelty <= 1`, `Ambiguity <= 1`, or pure read-only): skip `preflight` Steps 1–4; edit/lookup directly (`Tier 0/1`).
- **`B` — Standard** (`3–10` files or `Ambiguity=2` or `infra` dry-run): run **Steps 2 & 4** only (3–5 test cases; rollback + `--dry-run` for `infra`; outline + `Two-Pass` for `docs`).
- **`A` — Complex** (`10+` files, public API/state, or `Risk=3` DB/auth/prod): full **Steps 1–4** + batched **Phase Tooling Check**.
- **`S` — High-Stakes** (cross-repo/systemic, `Risk=3` + `Novelty >= 2`): full `preflight` + milestone **Plan** + 3–5 Q alignment/PoC + `worktree` (`code`) / snapshot (`infra`) / `Red-Team + Judge` (`research`/`docs`/high `Ambiguity`).

**Phase Tooling Check (`Standard`+ or `Novelty >= 2`)**: before finalizing the plan, verify needed CLIs (`Get-Command -ErrorAction SilentlyContinue` / `command -v`) and check manifests/MCP configs for libraries/servers; if missing, ask before installing or pick a fallback.

## 1. Gather References & Contradiction Check
- **Closed / Work repo**: Inspect existing modules, shared helpers, contracts, and `git log` inside the repository.
- **Personal / OSS repo**: Combine internal codebase patterns with external open-source references and any user-provided links.
- **Contradiction Check**: Query `python scripts/search-kb.py "<keywords>" --scope knowledge,journal --compact` to confirm the proposed plan does not contradict existing `MUST`/`SHOULD` rules, prior architectural decisions, or known gotchas.

## 2. Solution Model & Scope
- **Decision Ladder (Anti-Overengineering)**: before inventing new abstractions, check in order: (1) is this actually needed (YAGNI)? (2) does it already exist in the codebase? (3) does the language/stdlib or an installed dependency handle it? (4) can it stay a small direct change without a new layer?
- Define the goal, affected components, and exact integration seams (prefer existing seams over new ones).
- Break work into ordered milestones if multi-step.
- State explicit **non-goals** to prevent scope creep.

## 3. Edge-Case Pre-Mortem
Check upfront before coding:
- **Inputs & Boundaries**: `null`/undefined, empty collections, zero/negative/max values, malformed encoding/formats.
- **State & Concurrency**: idempotency, retries, partial failures, race conditions, file/resource locking.
- **Errors & Security**: authz/authn boundaries, untrusted input validation, safe error messages (no leaked secrets/PII).

## 4. Test-Case Matrix & Acceptance Gate (Pre-Implementation)
Draft a minimal test matrix before writing code, and **write failing tests before implementation** (Red-First) so tests are not fit to existing implementation:
- **Happy path**: primary expected flow(s).
- **Boundary cases**: limits, empty/single-item, format edge cases.
- **Negative / Failure cases**: invalid input, unauthorized access, dependency timeout/error.
- **User-Simulator Flag**: Decide upfront if the task changes user-facing UX/CLI/flows; if yes, mark it for a final black-box User-Simulator pass after Phase 2 (Tester) is green.

Proceed to implementation once the model and test matrix are clear (confirm with the user if architectural trade-offs or ambiguities remain).

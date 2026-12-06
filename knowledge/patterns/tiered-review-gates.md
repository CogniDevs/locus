# Pattern: Tiered Review Gates & Two-Pass Refinement

- **Level**: `[SHOULD / STANDARD]`
- **Tags**: `review`, `quality`, `tokens`, `workflow`, `checklists`

## Problem
Stuffing all coding, security, spec, and prose rules into an always-on system prompt bloats context and still fails during generation because models drift in long sessions. Conversely, running a full multi-agent review after every minor edit wastes tokens and creates deep lazy-loading chains (`A -> B -> C -> D`).

## Protocol

### 1. Three Review Tiers
- **Tier 0 — Always-On Baseline (0 extra reads)**: Core invariants only (no leaked secrets/PII, zero emojis, commit format, basic code cleanliness). Sufficient for trivial edits (small bugfixes, renames).
- **Tier 1 — Milestone Sanity Check (end of sub-task)**: Run linters/typecheckers/tests + a quick 3-5 point check against the task plan. No sub-agents.
- **Tier 2 — Final Review Gate (before PR, release, or final delivery)**: Triggered once at a major boundary. Spawns fresh-context reviewers (or runs dedicated checklists) using flat 1-hop loading.

### 2. Two-Pass Generation (Generate -> Polish)
Separate creative/logical synthesis from strict compliance checking:
1. **Pass 1 (Build)**: Generate code or prose freely, focusing on architecture, logic, and completeness.
2. **Pass 2 (Gate)**: Audit the output in a clean pass against the relevant domain checklist (`code-review`, `humanizer`, `preflight`, or project style rules).

### 3. Flat 1-Hop Routing, Dynamic Checklists & Token Guardrails
- **Max 1 Hop**: Route directly from the task type to the specific checklist/skill. Never chain `router -> hub -> meta-skill -> sub-checklist`.
- **Review-Time Dynamic Checklist (`C/B/A/S`)**: Do not assemble old-case checklists at `preflight`. Build them **at review time from `git diff`** (`blocks/core.md` + matching stack block(s) + `search-kb.py --compact`) scaled by grade: `C` skips assembly (Tier 1 linters/tests only); `B` runs inline (`<= 8` items, no extra subagent); `A` adds 1 lightweight critic pass (`flash`); `S` adds a dedicated Checklist-Critic inside `Red-Team + Judge`.
- **Do Not Duplicate Tooling**: Never ask an LLM to check formatting, imports, types, or syntax already enforced by linters (`eslint`, `ruff`, `tsc`, `clippy`) or unit tests.
- **1 Cycle + Delta Rule**: Run Tier 2 review once -> apply fixes -> re-verify **only** the modified hunks/findings (delta check), never the entire checklist from scratch.

### 4. End-to-End Feature Funnel (`Phase 0 -> Developer -> Tester -> User-Simulator`)

Do NOT run three agent personas in parallel on every iteration (burns tokens and loops on trivial bugs). Use a **sequential funnel** anchored by Phase 0 upfront and ending with a single User-Simulator gate at Tier 2:

1. **Auto-Trigger Heuristic (When the agent SHOULD invoke User-Simulator)**:
   - **Enable** when the deliverable changes user-facing UX, CLI ergonomics, bot/API flows, multi-step onboarding, error messages, or fulfills an open-ended goal ("make it convenient / clear").
   - **Skip** (stop at Tier 0/1) for internal refactors, pure library helpers covered by unit tests, dependency bumps, typo fixes, or config changes with no UX delta.
2. **Sequential Funnel**:
   - **Phase 0 — Preflight (`skills/engineering/preflight/SKILL.md`)**: Gather references, define scope/`non-goals`, run edge-case pre-mortem, draft the test-case matrix, and decide upfront whether Phase 3 (User-Simulator) is required.
   - **Phase 1 — Developer (main context)**: Implement feature + unit/integration checks + Tier 1 sanity check.
   - **Phase 2 — Tester (fact gate)**: Run build, real commands, or browser/E2E smoke checks. Fix all crashes, broken states, and contract errors **before** invoking the User role.
   - **Phase 3 — User-Simulator (1 black-box pass before delivery)**: Spawn a fresh-context subagent (or switch to a clean black-box pass) with **no source code** — give it only: (a) the user goal, (b) how to run/open the artifact, and (c) invariants (what must never break or be hidden).
     - Walk the real happy path + 1–2 realistic failure/confusion paths from the user's perspective.
     - Report at most 3–5 concrete `must-fix` friction points (unclear UI/CLI output, dead ends, surprising defaults, missing feedback).
     - Developer fixes them -> run **Delta Check** only on those points, then deliver.

### 5. Adversarial Red-Team + Judge (Tier 2, Ambiguous / High-Stakes Outputs)
A single session is poor at judging its own work. Use this **once at Tier 2** for high-stakes architecture, research, or prose without deterministic tests (keep `code-review` `Standards` and `Spec` axes separate; use `Judge` only to filter Red-Team critic outputs):
1. **Orthogonal Red-Team Critics (2–4)**: Spawn fresh-context critics with distinct lenses (e.g., assumptions/correctness, edge-cases/completeness, contradictions/hygiene). Cap each critic at **<= 5 concrete findings** with exact `file:line` citations or command outputs.
2. **Judge Gate**: Pass critic reports to one fresh **Judge** pass to filter false positives and noise (spot-checking only disputed claims), returning actionable must-fix items for **1 Cycle + Delta** resolution.
3. **Process over Lucky Guess**: Weight verification by *how* the answer was reached (primary sources, real tool checks), not just whether a final number looks plausible.

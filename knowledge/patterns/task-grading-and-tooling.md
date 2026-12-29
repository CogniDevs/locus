# Pattern: Task Complexity Grading & Phase Tooling Check

- **Level**: `[SHOULD / STANDARD]`
- **Tags**: `grading`, `preflight`, `tooling`, `risk`, `planning`, `workflow`

## Problem
Applying the same heavy preflight and multi-agent review pipeline to every task wastes tokens on trivial edits, while skipping planning or tool verification on high-stakes tasks causes rework and blind spots.

## 1. Four Profiles (`C / B / A / S`) & Domain Matrix
Pure read-only lookups and obvious 1–2 file edits (`Micro`) skip grading and `preflight` directly. For non-trivial tasks, run `python scripts/grade-task.py --kind <code|research|infra|docs> --scope <1..3> --risk <0..3> --novelty <0..3> --ambiguity <0..2> --coupling <0..2> --context <personal|oss|work>` (supports comma-separated hybrid kinds like `--kind code,infra`):

```
Score = ContextMultiplier * (0.5 * Scope + (Risk + 0.8 * Novelty + 0.6 * Ambiguity) * (1 + 0.2 * Coupling * (Scope - 0.5)))
```

- **Scope (`1..3`)**: `1` (1–2 files), `2` (3–10 files), `3` (10+ files / cross-repo).
- **Risk (`0..3`)**: `0` (read-only/docs), `1` (UI/CLI/local config/tests), `2` (public API, state/concurrency), `3` (DB migrations, auth/security, prod CI/CD/infra — enforces at least `A` / `Complex`).
- **Novelty (`0..3`)**: `0` (known pattern), `1` (needs search), `2` (new stack / arch forks — triggers `Phase Tooling Check`), `3` (unfamiliar domain).
- **Ambiguity (`0..2`)**: `0` (auto-tested), `1` (UX/manual check), `2` (subjective / no deterministic tests — enforces at least `B` / `Standard` and suggests `Red-Team + Judge` at `A`/`S`).
- **Coupling (`0..2`, default `1`)**: `0` (splittable -> `parallel_sharded` when `Scope >= 2` and safe), `1` (standard), `2` (tightly coupled -> `sequential_isolated`).
- **ContextMultiplier**: `1.0` (`personal`), `1.2` (`oss`), `1.4` (`work`).

Formal badges (`[C | code]`, `[B | infra]`, `[A | research]`, `[S | code,infra]`) are human-readable labels for reports and journal logs; use **Profile × Domain** to plan checks. Run those requested, necessary for correctness or required at this stage. Offer the rest. Full, repeat and independent reviews require explicit requests. Use `optional_reviews` from the grader to choose what to offer.

| Score | Badge | Profile | `code` | `research` | `infra` | `docs` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `<= 2.20` | `C` | **Micro** | Direct edit (`Tier 0/1`) | Targeted `rg` / `search-kb` | Syntax lint | Direct edit + link check |
| `2.21–4.50` | `B` | **Standard** | Scope, Non-goals, 3–5 test scenarios | Questions + 2+ primary sources | Rollback note + `--dry-run` | Outline + `Two-Pass` |
| `4.51–7.50` | `A` | **Complex** | Full `preflight` | Evidence audit | Pre-Mortem + `--dry-run` | References + fact/link audit |
| `> 7.50` | `S` | **High-Stakes** | Plan + checkpoints, PoC if needed | Brief + checkpoints | Snapshot + staged rollout | Outline + source audit |

## 2. Phase Tooling Check (`Standard`+ or `Novelty >= 2`)
Before finalizing the plan, identify practitioner tools per phase and run **one batched check** for unverified tools:
- **Local CLIs** (`rg`, `gh`, `pytest`, `terraform`, `docker`): check via `Get-Command <cmd> -ErrorAction SilentlyContinue` (PowerShell) or `command -v <cmd>` (POSIX).
- **Libraries / MCPs / Subagents**: check via project manifest (`package.json`, `pyproject.toml`), MCP tool declarations, or harness config — never via `command -v`.
- **Missing Tool Fallback**: if a required tool is missing, either ask the user before installing or switch to an explicit documented fallback (e.g., Playwright/DevTools MCP if `browser` subagent is unavailable).

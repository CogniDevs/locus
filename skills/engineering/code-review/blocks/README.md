# Modular Review Checklist Blocks

This directory holds composable, 1-hop review checklist blocks used by `preflight` (before coding) and `code-review` (Tier 2 gate).

## Layout
- `core.md` — universal baseline loaded for every non-trivial code task.
- `<stack-or-domain>.md` — optional project/stack blocks (for example: `frontend-web.md`, `backend-api.md`, `go-cli.md`, `python-app.md`, `ci-release.md`).

## Authoring Rules
1. **Do Not Duplicate Tooling**: Never add rules already enforced by `eslint`, `prettier`, `tsc`, `ruff`, `clippy`, `golangci-lint`, or CI checks.
2. **Flat 1-Hop Loading**: Select only `core.md` plus blocks matching the changed files (`git diff --name-only`). Do not nest or chain blocks.
3. **Keep It Compact & Actionable**: Prefer short, verifiable `- [ ]` checks focused on edge cases, contracts, security, and recurring pitfalls.
4. **Update In-Place (Lesson Pass)**: When a review miss or user correction reveals a recurring pattern, patch the matching block in place rather than creating overlapping files.

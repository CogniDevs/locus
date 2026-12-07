# Pattern: Model Cascade, Human-Attention State Machine & Write-Gate

- **Level**: `[SHOULD / STANDARD]`
- **Tags**: `agents`, `orchestration`, `model-cascade`, `write-gate`, `workflow`

## Problem
Autonomous repo-maintenance and multi-agent pipelines waste frontier-model budget on trivial triage while still overwhelming maintainers with ambiguous questions, unverified pushes, and noisy mixed diffs.

## Protocol

### 1. Cheap-First Model Cascade
Route stages by cognitive cost:
1. **Local embeddings / heuristics**: sync, similarity search, duplicate detection.
2. **Small / fast models**: type classification, priority grading, initial triage (with an optional second opinion only when uncertain).
3. **Frontier models**: implementation, complex debugging, architectural review.

### 2. Optimize Around Human Attention
Maintainer judgment is the scarce resource, not token cost:
- Give each tracked item a single explicit state (`not started`, `working`, `waiting`, `needs answer`, `on hold`, `merged`, `closed`).
- Every `waiting` state MUST name the exact condition that ends it.
- Every escalation (`needs answer`) MUST carry **one concrete recommendation** that a maintainer can approve or reject in a few words.

### 3. Single Write-Gate & Clean Diffs
- Route all external repository mutations (pushes, merges, releases, status/label writes) through a **single write-gate** that enforces mechanical checks (lease/lock, linters, tests, safe-merge).
- Separate **code moves / refactors** from **behavior changes** into distinct commits or PRs so reviewers can verify a move purely as a move.

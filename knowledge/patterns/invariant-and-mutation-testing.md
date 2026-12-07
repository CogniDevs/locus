# Pattern: Invariant, Hostile-Input & Mutation Testing

- **Level**: `[SHOULD / STANDARD]`
- **Tags**: `testing`, `mutation-testing`, `hostile-input`, `invariants`, `quality`

## Problem
LLM-generated test suites often look comprehensive while catching very few real regressions: they assert hardcoded constants or wall-clock timings, mirror implementation details, or omit malformed inputs.

## Protocol

### 1. Invariant & Relational Assertions
- Assert **relations and invariants** (`wider than`, `inside`, `monotonic`, `changed`, `round-trips`) rather than arbitrary chosen constants or timings.
- Do not write tests that verify wiring, constants, or third-party library behavior that a reader can verify directly.
- Never delete, weaken, skip, or mark a failing test as ignored to make CI pass, and never "rerun until green" on flaky tests.
- If a test must be quarantined (`#[ignore]` / skip), do it in a separate tracked PR listing every quarantined test — never inside an unrelated feature or fix PR.

### 2. Hostile-Input Sweep & Bounded Resources
- Every bug fix should add a test that fails without the fix (and be verified by reverting the fix once).
- Every crash, panic, or parser failure fix MUST add its triggering input to a dedicated **hostile-input / corpus sweep** so parsers remain hardened against malformed inputs.
- Treat all external/file inputs as hostile in non-test code: return typed errors instead of panicking (`unwrap`/`expect`/`panic`), and enforce explicit bounds on recursion depth and memory allocations.

### 3. Mutation Check for Critical Modules
- For critical core, validation, and storage modules, verify test effectiveness with deliberate bug injections (a manual fault-injection pass via `skills/engineering/mutation-check/SKILL.md`, or a project-local mutation script if present) and track how many injected faults the suite catches vs. equivalent mutants.

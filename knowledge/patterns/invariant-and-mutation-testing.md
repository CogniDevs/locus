# Pattern: Invariant, Hostile-Input & Mutation Testing

- **Level**: `[SHOULD / STANDARD]`
- **Tags**: `testing`, `mutation-testing`, `hostile-input`, `invariants`, `quality`

## Problem
LLM-generated test suites often look comprehensive while catching very few real regressions: they assert hardcoded constants or wall-clock timings, mirror implementation details, or omit malformed inputs.

## Protocol

### 1. Invariant & Relational Assertions
- Assert **relations and invariants** (`wider than`, `inside`, `monotonic`, `changed`, `round-trips`) rather than arbitrary chosen constants or timings.
- Do not write tests that verify wiring, constants, or third-party library behavior that a reader can verify directly.
- Never delete, weaken, skip, or mark a failing test as ignored to make CI pass.

### 2. Hostile-Input Sweep & Bounded Resources
- Every bug fix should add a test that fails without the fix (and be verified by reverting the fix once).
- Every crash, panic, or parser failure fix MUST add its triggering input to a dedicated **hostile-input / corpus sweep** so parsers remain hardened against malformed inputs.
- Treat all external/file inputs as hostile in non-test code: return typed errors instead of panicking (`unwrap`/`expect`/`panic`), and enforce explicit bounds on recursion depth and memory allocations.

### 3. Mutation Check for Critical Modules
- For critical core, validation, and storage modules, verify test effectiveness with deliberate bug injections (a `mutation_check` pass) and track how many injected faults the suite catches vs. equivalent mutants.

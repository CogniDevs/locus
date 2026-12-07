---
name: mutation-check
description: Audit test suite strength on critical modules by injecting deliberate faults (mutation testing) and classifying caught vs. surviving mutants. Use when hardening core validators, parsers, or storage logic.
---

# Mutation Check

Verify that tests actually catch bugs rather than merely executing lines.

## When to Use
- Critical validation, parsing, serialization, or atomic storage modules.
- After writing a new test suite for a high-risk core module.

## Process

### 1. Select Target & Baseline
1. Pick one cohesive module (e.g., validator, parser, state machine, store).
2. Run the existing test suite first and confirm 100% pass.

### 2. Inject Deliberate Faults (Mutants)
Apply 5-15 small, realistic single-line mutations one at a time (manually, or via a project-local mutation script if present):
- Flip comparison operators (`<` <-> `<=`, `==` <-> `!=`, `&&` <-> `||`).
- Invert boundary guards or early returns.
- Drop a required validation check, digest check, or error propagation.
- Off-by-one shifts on slice/buffer/bounds checks.

### 3. Classify Results
For each mutant, run the module's test suite and record:
- **Caught (Killed)**: at least one test fails.
- **Equivalent**: behavior is provably identical to the original (document the reason).
- **Survived**: tests still pass despite a real behavioral bug — **gap found**.

### 4. Close Gaps & Restore Clean State
1. Revert every injected mutation so the working tree has zero leftover test edits.
2. For each surviving non-equivalent mutant, add an invariant or boundary test that kills it.
3. Re-run the full suite and report: `caught / total (equivalent)`.

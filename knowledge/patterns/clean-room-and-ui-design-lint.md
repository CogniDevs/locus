# Pattern: Clean-Room Isolation & UI Design Lint

- **Level**: `[SHOULD / STANDARD]`
- **Tags**: `clean-room`, `ui`, `linting`, `architecture`, `licensing`

## Problem
Clean-room reimplementations risk accidental IP or incompatible-license contamination when one agent inspects a proprietary/GPL product and writes code in the same context. Meanwhile, UI codebases accumulate hardcoded pixel sizes and raw color literals outside design tokens.

## Protocol

### 1. Clean-Room Spec / Code Separation
When studying an existing product or reference implementation to build a clean-room alternative:
- **Observer / Spec agent**: inspects the target and writes only a behavioral specification (inputs, outputs, invariants, edge cases).
- **Implementer agent**: writes code strictly from the behavioral specification without access to the original binary, install, or GPL/LGPL/AGPL/proprietary source.
- Record provenance and license compatibility for every fixture, asset, font, and test corpus item in the same change.
- Enforce a strict SPDX license allowlist (treat copyleft/file-level licenses like `MPL-2.0` as unmodified-dependency-only unless explicitly approved).
- Keep committed binary test fixtures small (e.g., `<100 KB`); store large binary test suites in dedicated external corpus repositories.

### 2. UI Design Lint (No Magic Literals)
- Enforce UI consistency mechanically with a static lint pass (e.g., banning hardcoded `literal-size`, raw colors, or spacing magic numbers outside theme tokens).
- Allow exceptions only via an explicit, reason-documented allowlist (e.g., `[[exempt]]` with a `reason` field).

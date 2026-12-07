# Pattern: Shipped Process Safety, Time Math & Guard Hygiene

- **Level**: `[MUST / STANDARD]`
- **Tags**: `security`, `windows`, `installers`, `processes`, `time`, `guards`

## Problem
1. Shipped desktop apps, launchers, and installers that shell out through script hosts (`powershell.exe`, `cmd.exe /c`, `sh -c`) trigger antivirus behavioral blocks on end-user machines.
2. Hand-rolled UTC/calendar/leap-year math silently breaks on edge dates.
3. Contributors remove "redundant" safety guards because the code didn't explain what regression or OS quirk they prevent.

## Protocol

### 1. No Script Hosts in Shipped Code & Installers
- Shipped application code, launchers, helpers, and installer custom actions MUST NOT invoke script hosts or proxy loaders by name:
  - Windows: `powershell.exe`, `pwsh`, `cmd.exe /c`, `wscript`, `cscript`, `mshta`, `rundll32`, `regsvr32`.
  - macOS / Linux: `osascript`, `sh -c`, `bash -c` with dynamically constructed commands.
- Use native OS APIs or direct executable invocations with explicit argument arrays.
- Treat any new process-spawn call (`Command::new`, `CreateProcess`, `ShellExecute`, installer custom action) as security-sensitive during review.
- *(Scope note: applies to shipped code and installers, not CI workflows or local dev scripts.)*

### 2. No Hand-Rolled Calendar or UTC Math
- Never hand-roll days-to-date conversions, leap-year logic, or timezone offset math. Use a vetted calendar library (`chrono`, `jiff`, `time`, stdlib).
- Only formatting strings belong to application code.

### 3. Guards Say Why
- Every non-obvious validation guard or defensive check MUST carry a concise comment explaining **what failure mode it prevents**, not just what it checks.
- Never remove a guard during refactoring without reading its rationale and verifying the underlying invariant still holds.

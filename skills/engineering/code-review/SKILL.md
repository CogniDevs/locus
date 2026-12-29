---
name: code-review
description: Review changes since a fixed point (commit, branch, tag) in parallel along Standards and Spec axes. Use when reviewing a branch, PR, WIP diff, or "review since X".
---

Two-axis review of the diff between `HEAD` and a fixed point the user supplies:

- **Standards**: does the code conform to this repo's documented coding standards?
- **Spec**: does the code faithfully implement the originating issue / spec?

Both axes run as **parallel sub-agents** so they don't pollute each other's context, then this skill aggregates their findings. Start every sub-agent with a fresh context window.

The issue tracker (GitHub, GitLab, or local files) should have been configured or provided by the user.

## Process

### 1. Pin the fixed point

Whatever the user said is the fixed point (a commit SHA, branch name, tag, `main`, `HEAD~5`, etc.). If they didn't specify one, ask for it.

Capture the diff command once: `git diff <fixed-point>...HEAD` (three-dot, so the comparison is against the merge-base). Also note the list of commits via `git log <fixed-point>..HEAD --oneline`.

Before going further, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty. A bad ref or empty diff should fail here, not inside two parallel sub-agents.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. Issue references in the commit messages (`#123`, `Closes #45`, GitLab `!67`, `JIRA-45`), fetched via your issue tracker CLI (`gh`, `glab`) or MCP if available. If ticket references exist but no tracker CLI/MCP is configured, **proactively offer** to connect the CLI/MCP or have the user paste the issue/spec text rather than silently skipping the Spec axis.
2. A path the user passed as an argument.
3. A spec file under `docs/`, `specs/`, or `.scratch/` matching the branch name or feature.
4. If nothing is found, ask the user where the spec is. If they say there isn't one, the **Spec** sub-agent will skip and report "no spec available".

### 3. Identify the standards sources & build the review-time checklist

Search the repo for every file that documents how code should be written. When `CODING_STANDARDS.md` or `CONTRIBUTING.md` exists, it must be on the list.

Assemble the **review-time checklist** strictly from the actual `git diff` (not preflight) and scale by task grade (`C/B/A/S`):
- **`C` (Micro)**: skip checklist assembly (Tier 1 linters/tests only).
- **`B` (Standard)**: inline review checklist from `git diff --name-only` (`blocks/core.md` + matching stack block + `search-kb.py --compact`, `<= 8` items, no extra subagent).
- **`A` (Complex)**: review-time assembled checklist from `git diff` + 1 lightweight critic pass (`flash`).
- **`S` (High-Stakes)**: review-time assembled checklist from `git diff` + dedicated Checklist-Critic inside `Red-Team + Judge`.

Combine repo standards + matched block(s) + relevant KB gotchas + the smell baseline below (skipping anything tooling enforces), then drive both the review and the **Delta** check against it.

On top of whatever the repo documents, the Standards axis always carries the **smell baseline** below: a fixed set of Fowler code smells (_Refactoring_, ch.3) that applies even when a repo documents nothing. Two rules bind it:

- **The repo overrides.** A documented repo standard always wins; where it endorses something the baseline would flag, suppress the smell.
- **Always a judgement call.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation. Like any standard here, skip anything tooling already enforces.

Each smell reads *what it is* → *how to fix*; match it against the diff:

- **Mysterious Name**: a function, variable, or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design's murky.
- **Duplicated Code**: the same logic shape appears in more than one hunk or file in the change. → extract the shared shape, call it from both.
- **Feature Envy**: a method that reaches into another object's data more than its own. → move the method onto the data it envies.
- **Data Clumps**: the same few fields or params keep travelling together (a type wanting to be born). → bundle them into one type, pass that.
- **Primitive Obsession**: a primitive or string standing in for a domain concept that deserves its own type. → give the concept its own small type.
- **Repeated Switches**: the same `switch`/`if`-cascade on the same type recurs across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery**: one logical change forces scattered edits across many files in the diff. → gather what changes together into one module.
- **Divergent Change**: one file or module is edited for several unrelated reasons. → split so each module changes for one reason.
- **Speculative Generality**: abstraction, parameters, or hooks added for needs the spec doesn't have. → delete it; inline back until a real need shows.
- **Message Chains**: long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man**: a class or function that mostly just delegates onward. → cut it, call the real target direct.
- **Refused Bequest**: a subclass or implementer that ignores or overrides most of what it inherits. → drop the inheritance, use composition.

In addition to Fowler smells, check these **Engineering Baseline** axes (again, skip anything linters/typecheckers already enforce):

- **Logic & Edge Cases**: boundary values, `null`/empty inputs, swallowed exceptions, unclosed resources/handles, race conditions.
- **AppSec**: SQL/command/XSS injection risks, untrusted input validation, missing authz/authn checks, secrets or PII in logs/error responses.
- **Stack Modernity**: deprecated APIs, legacy workarounds where the repo's target runtime/framework provides clean native primitives, or reinvented helpers.

### 4. Spawn both sub-agents in parallel

Issue both sub-agent calls together, in the foreground, and aggregate the reports they return.

**Standards sub-agent prompt** should include:

- The full diff command and commit list.
- The list of standards-source files you found in step 3, **plus the smell baseline and engineering baseline from step 3** pasted in full (the sub-agent has no other access to it).
- The brief: "Report, per file/hunk where relevant, (a) every place the diff violates a documented standard: cite the standard (file + the rule); and (b) any baseline smell or engineering-baseline issue (edge case, AppSec, stack modernity) you spot: name it and quote the hunk. Distinguish hard violations from judgement calls: documented-standard breaches and AppSec flaws can be hard, while baseline smells are judgement calls, and a documented repo standard overrides the baseline. Skip anything tooling enforces. Under 450 words."

**Spec sub-agent prompt** should include:

- The diff command and commit list.
- The path or fetched contents of the spec.
- The brief: "Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep); (c) requirements that look implemented but where the implementation looks wrong; and (d) test-case coverage: verify existing spec test cases are covered, or if none were provided, draft a compact 3-5 case matrix (happy path, boundary, negative) and note what is untested. Quote the spec line for each finding. Under 450 words."

If the spec is missing, skip the Spec sub-agent and note this in the final report.

### 5. Aggregate & Delta Rule

Present the two reports under `## Standards` and `## Spec` headings, verbatim or lightly cleaned. Do **not** merge or rerank findings, because the two axes are deliberately separate (see _Why two axes_).

End with a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any). Don't pick a single winner across axes: that's the reranking the separation exists to prevent.

**Token Economy (1 Cycle + Delta)**: After fixes are applied, re-verify affected behavior, dependencies and previously flagged items — repeat the full review only on explicit request. Preserve required project checks.

## Why two axes

A change can pass one axis and fail the other:

- Code that follows every standard but implements the wrong thing → **Standards pass, Spec fail.**
- Code that does exactly what the issue asked but breaks the project's conventions → **Spec pass, Standards fail.**

Reporting them separately stops one axis from masking the other.

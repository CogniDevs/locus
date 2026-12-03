---
name: research
description: Investigate a question or gather implementation references using either Internal-First mode (closed/work repos) or External/OSS mode (GitHub, primary docs, specs). Use when researching a topic, gathering API facts, or evaluating open-source references.
---

Spin up a **background agent** (or run focused searches) with a fresh context window so primary work stays clean.

## Mode Selection

Choose the mode based on the project context:

### 1. Internal-First Mode (Closed / Work Repositories)
Use when working in private or corporate repos where external code cannot be referenced or copied:
1. Search the repository first for existing patterns, similar modules, shared helpers, API contracts, and recent `git log` decisions.
2. Check local specs, ADRs, `CONTRIBUTING.md`, or issue descriptions.
3. Extract conventions and constraints directly from the codebase before designing new abstractions.

### 2. External / OSS Mode (Personal / Open-Source)
Use when looking for proven architectures, libraries, or agent skills in public sources:
1. **Search code, not just blogs**: Prefer `gh search repos`, `gh search code`, or GitHub qualifiers (`stars:>100`, `language:...`, `pushed:>YYYY-MM-DD`, `path:SKILL.md`).
2. **Inspect before cloning**: Fetch `README.md`, `SKILL.md`, or key source files via `raw.githubusercontent.com` / GitHub API, or pack a target folder with `repomix` / `gitingest` when reviewing structure.
3. **Evaluate quality**: Record license, maintenance freshness, and *what specifically to adopt* (pattern, architecture, or edge-case handling) vs what to skip.
4. **Prioritize primary sources**: Official docs, source code, RFCs, and specs over secondary blog summaries. Follow every claim back to its owning source.

## Output
- Write findings to a single concise Markdown note (or return a structured summary if no file was requested), citing every source URL or repo path.
- Separate verified facts from inferences.

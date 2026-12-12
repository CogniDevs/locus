# Context Economy & Zero-Schema CLI Pattern

[MUST] Context window is a finite attention budget: every unused schema, verbose dump, or stale rule degrades reasoning quality.

## Principles

Apply the [context budget](../../docs/context-hooks.md) before considering any role below. Prefer one agent and scoped scripts.

1. **Zero-Schema CLI > Heavy MCP Schemas**: Prefer concise CLI tools (`search-kb.py --compact`, `git`, `gh`) over loading dozens of large MCP tool definitions when a 1-line command suffices.
2. **3-Step Retrieval (`Index -> Timeline -> Details`)**:
   - Step 1: `python scripts/search-kb.py "<keywords>" --compact` (~minimal tokens).
   - Step 2: `python scripts/search-kb.py --timeline YYYY-MM-DD` for chronological context.
   - Step 3: `read_file` only on the specific target file(s) needed.
3. **Model Tiering & Scoped Subagent Context**: Match the model tier to the actual cognitive load of each role rather than defaulting every subagent to `inherit` — reserve strong models for architecture, subtle debugging, multi-perspective `Red-Team` analysis, and `Judge` synthesis where deep reasoning matters, while routing mechanical exploration, file inventory, log filtering, and narrow checks to lighter models. Where applicable, pass a focused brief (changed files, git diff, or a pre-distilled summary) instead of having every subagent re-read the entire repository from scratch.
4. **Distill-and-Reset (Avoid the Dumb Zone)**: Reasoning quality degrades once context crosses ~100k–200k tokens, and mid-task auto-compaction loses nuance. Run `/distill-session` and start a fresh session (or compact manually with explicit keep-instructions) instead of dragging stale context forward.
5. **On-Demand Skills & Scoped MCPs**: Keep global skills and MCP configs minimal; scope project skills and MCP servers to the repository and disable unused tools per harness (see [`docs/on-demand-skills.md`](../../docs/on-demand-skills.md)).
6. **Proactive Tooling Offer without Silent Degradation**: Default to zero-schema CLIs (`gh`, `npx repomix`, `git`). Proactively offer an MCP or plugin (e.g., Context7 for versioned library docs, Playwright/Chrome DevTools for live DOM, SaaS MCPs for Jira/Figma/Docs) only when it materially improves accuracy, access, or token efficiency — never silently degrade when a critical source is unreachable, and ban cloud/external MCPs in Internal-First closed repositories.

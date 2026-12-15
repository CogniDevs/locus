# Docs Catalog (Long-Form Guides)

Long-form guides, architecture notes, and portable packs live under `docs/` and are listed here. They are **never** indexed in `knowledge/index.json` (which is reserved for atomic cards).

| Guide | Tags | Description |
| :--- | :--- | :--- |
| [auto-save-hooks.md](./auto-save-hooks.md) | `hooks`, `claude-code`, `distill` | Optional lifecycle hook examples to trigger `audit-kb.py` and `/distill-session`. |
| [context-hooks.md](./context-hooks.md) | `hooks`, `context`, `tokens`, `usage` | Context budget warnings, delegation gating, and rolling token usage monitor across six clients. |
| [on-demand-skills.md](./on-demand-skills.md) | `skills`, `mcp`, `context-economy` | Per-harness recipes (Claude Code, Codex, Cursor, Gemini CLI, Antigravity) for on-demand skills and scoped MCPs. |

- [Activity palaces](./palaces.md) — Optional activity-specific skills and scoped search.

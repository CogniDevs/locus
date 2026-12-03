# Context Economy & Zero-Schema CLI Pattern

[MUST] Context window is a finite attention budget: every unused schema, verbose dump, or stale rule degrades reasoning quality.

## Principles
1. **Zero-Schema CLI > Heavy MCP Schemas**: Prefer concise CLI tools (`search-kb.py --compact`, `git`, `gh`) over loading dozens of large MCP tool definitions when a 1-line command suffices.
2. **3-Step Retrieval (`Index -> Timeline -> Details`)**:
   - Step 1: `python scripts/search-kb.py "<keywords>" --compact` (~minimal tokens).
   - Step 2: `python scripts/search-kb.py --timeline YYYY-MM-DD` for chronological context.
   - Step 3: `read_file` only on the specific target file(s) needed.
3. **Model Tiering**: Route fast lookup, summarization, or simple edits to lightweight models; reserve high-reasoning models for architecture, debugging, and code review.
4. **Distill-and-Reset**: When a conversation grows long, run `/distill-session` and start fresh instead of dragging stale context forward.

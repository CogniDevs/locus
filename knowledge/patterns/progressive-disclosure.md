# Progressive Disclosure in Agent Steering

Do not front-load all rules, project docs, or history into `AGENTS.md` or the initial system prompt.

1. Keep `AGENTS.md` as a slim cognitive router (`<= 200` non-empty lines).
2. Store deep domain knowledge in `hubs/`, long-form guides in `docs/`, atomic loci in `knowledge/`, and workflows in `skills/`.
3. Load detailed files **only** when the user's current intent matches a condition in the routing table or via `python scripts/search-kb.py "<keywords>" --compact`.
4. Keep `CLAUDE.md`, `GEMINI.md`, and `.cursorrules` pointer-only (`<= 8` non-empty lines referencing `AGENTS.md`).

---
name: git-discipline
description: Engineering guidelines for Git commit discipline, atomic commits, and safe non-interactive pushes
---

# Git Discipline

## Commit Style
- Default to Conventional Commits: `<type>(<scope>): <concise imperative summary>` (e.g., `feat(search): add --compact mode`, `fix(audit): handle empty index`).
- Respect any project-specific override in `memory/user-preferences.md` or `hubs/<project>.md`.
- Keep commits atomic: one logical change per commit. Never commit `.env`, API keys, or build artifacts (`dist/`, `build/`, `*.db`).

## Non-Interactive Operations
- Set `GIT_TERMINAL_PROMPT=0` in automated shells so git fails fast instead of hanging on GUI credential prompts.
- Never run `git push --force` to shared branches (`main`, `master`) or bypass hooks (`--no-verify`) without explicit user approval.

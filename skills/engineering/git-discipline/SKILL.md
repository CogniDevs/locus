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

## History Hygiene & Safe Squashing
- **Amend/Squash micro-fixups**: Fold typo, formatting, or review follow-up fixes into the unpushed or active working commit (`git commit --amend` / `git reset --soft`) instead of leaving noisy fixup trails.
- **Checkpoint before risky edits**: Before a risky refactor, commit the last known-working state as a checkpoint so you can safely roll back; only squash after tests and builds pass.
- **Protect released boundaries**: Never rewrite history at or below an existing release tag (`v*`), and use `--force-with-lease` (never raw `--force`) only when explicitly requested by the user.

## Collision Avoidance & PR Separation
- **Claim before work**: Search open/closed issues, PRs, and recent target-branch commits before implementing (and again right before opening a PR) to avoid duplicating active work.
- **Separate moves from behavior**: Keep pure file moves/refactors in a separate commit or PR from behavior changes so each can be reviewed cleanly.
- **No agent attribution**: Do not add AI/agent attribution trailers (such as agent `Co-authored-by`) unless explicitly requested.

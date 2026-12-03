# Optional Auto-Save Hooks (Safety Net)

To log milestones automatically into git-tracked Markdown (`journal/YYYY-MM/YYYY-MM-DD.md`) without external databases, pair `scripts/auto-log.py` with lifecycle hooks in your AI client.

## Claude Code (`.claude/settings.json` or `~/.claude/settings.json`)
Add a `Stop` or `SessionEnd` hook that runs `audit-kb.py` (or `auto-log.py --from-git .`):

```json
{
  "hooks": {
    "Stop": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "python scripts/audit-kb.py"
          }
        ]
      }
    ]
  }
}
```

For external project repos, keep personal hooks in `~/.claude/settings.json` pointing to your `Locus` path so project repositories stay unaware of `Locus` (**One-Way Visibility**).

## Git-Tracked Auto-Logging (`scripts/auto-log.py`)
Agents or shell hooks can append deduplicated daily entries directly into Markdown:
```bash
python scripts/auto-log.py --topic "Auth Refactor" --summary "Switched refresh flow to atomic rotation" --keywords "auth, refresh" --from-git /path/to/repo
```

## Codex / OpenCode / Cursor / Antigravity
- Run `python scripts/connect.py --target all --apply` to attach `Locus` to Gemini/Antigravity, Claude Code, Codex, and OpenCode.
- In CI, `.github/workflows/audit.yml` runs `unittest` and `python scripts/audit-kb.py --strict` on every push and PR.

# Optional Auto-Save Hooks (Safety Net)

To log milestones automatically into git-tracked Markdown (`journal/YYYY-MM/YYYY-MM-DD.md`) without external databases, pair `scripts/auto-log.py` with lifecycle hooks in your AI client.

## Claude Code (`~/.claude/settings.json`)
Register `hook-session-start.py` and `hook-session-stop.py` globally in `~/.claude/settings.json` (or per-project in `.claude/settings.json`) so external repositories stay unaware of `Locus` (**One-Way Visibility**):

```json
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"/path/to/Locus/scripts/hook-session-start.py\" --client claude"
          }
        ]
      }
    ],
    "Stop": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "python \"/path/to/Locus/scripts/hook-session-stop.py\" --client claude",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

## OpenAI Codex (`~/.codex/hooks.json`)
Register the same hooks in `~/.codex/hooks.json` (then approve them once via `/hooks` inside Codex CLI):

```json
{
  "hooks": {
    "SessionStart": [
      {
        "type": "command",
        "command": "python \"/path/to/Locus/scripts/hook-session-start.py\" --client codex",
        "timeout": 5
      }
    ],
    "Stop": [
      {
        "type": "command",
        "command": "python \"/path/to/Locus/scripts/hook-session-stop.py\" --client codex",
        "timeout": 10
      }
    ]
  }
}
```

## Git-Tracked Auto-Logging (`scripts/auto-log.py`)
Agents or shell hooks can append deduplicated daily entries directly into Markdown:
```bash
python scripts/auto-log.py --topic "Auth Refactor" --summary "Switched refresh flow to atomic rotation" --keywords "auth, refresh" --from-git /path/to/repo
```

## Antigravity (`~/.gemini/config/hooks.json`)
For zero-overhead automatic context injection on session start and silent draft capture into `inbox/` on substantive sessions, register `scripts/hook-session-start.py` and `scripts/hook-session-stop.py`:

```json
{
  "locus-memory": {
    "enabled": true,
    "SessionStart": [
      {
        "type": "command",
        "command": "python \"/path/to/Locus/scripts/hook-session-start.py\"",
        "timeout": 5
      }
    ],
    "Stop": [
      {
        "type": "command",
        "command": "python \"/path/to/Locus/scripts/hook-session-stop.py\"",
        "timeout": 10
      }
    ]
  }
}
```

- `hook-session-start.py` dynamically matches `workspacePaths`/`cwd` against `hubs/*.md` and `knowledge/index.json` domains and injects a compact ~80-token table of contents once per session.
- `hook-session-stop.py` silently writes/updates a draft in `inbox/YYYY-MM-DD-session-<id>.md` only when the session recorded file edits or errors, or produced a walkthrough or implementation plan, returning `{}` with zero extra tokens.

## Codex / OpenCode / Cursor / Antigravity
- Run `python scripts/connect.py --target all --apply` to attach `Locus` to Gemini/Antigravity, Claude Code, Codex, and OpenCode.
- In CI, `.github/workflows/audit.yml` runs `unittest` and `python scripts/audit-kb.py --strict` on every push and PR.

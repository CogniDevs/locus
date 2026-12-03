# Optional Auto-Save Hooks (Safety Net)

To avoid forgetting `/distill-session` before closing a long session, you can configure lightweight lifecycle hooks in your AI client.

## Claude Code (`.claude/settings.json` or `~/.claude/settings.json`)
Add a `Stop` or `SessionEnd` reminder hook that runs a quick KB health check and reminds you to distill milestones:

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

For external project repos, point the command to your local `Locus` path (or keep it optional on manual `/distill-session`) so external repos stay unaware of `Locus` (**One-Way Visibility**).

## Cursor / Windsurf / Codex CLI
- Add a habit or workspace snippet to run `/distill-session` before `/compact` or switching branches.
- In CI, `.github/workflows/audit.yml` runs `python scripts/audit-kb.py --strict` automatically on every push and PR.

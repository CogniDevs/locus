# On-Demand Skills & Scoped MCPs

Global skill descriptions and MCP tool schemas are injected into every session. Keep global configs minimal, scope project-specific skills and MCP servers to the repository, and disable unused tools per harness.

## Claude Code (`.claude/skills/`, `.mcp.json`)

- **Project skills**: Place repo-specific skills in `.claude/skills/<name>/SKILL.md` instead of `~/.claude/skills/`.
- **Manual-only invocation**: Add `disable-model-invocation: true` to a skill's YAML frontmatter to keep its description out of context (0 tokens until invoked via `/skill-name`).
- **MCP Tool Search & `/context`**: Keep `ENABLE_TOOL_SEARCH=true` (or `auto:N`, enabled by default) so Claude Code defers loading large MCP schemas until needed. Inspect active context usage anytime with `/context`.
- **Disable noisy project MCPs**: Block servers from a repo's `.mcp.json` using `disabledMcpjsonServers` in `~/.claude/settings.json` or `.claude/settings.local.json`:
  ```json
  {
    "disabledMcpjsonServers": ["heavy-repo-mcp"]
  }
  ```
  Note: `disabledMcpjsonServers` applies only to project `.mcp.json` servers; user-level MCPs in `~/.claude.json` are managed via `/mcp` or `claude mcp remove <name>`.
- **Subagents for heavy reads**: Delegate broad codebase surveys to `Explore` or read-only subagents so raw file dumps stay out of the main session.

## OpenAI Codex (`.agents/skills/`, `.codex/config.toml`)

- **Project skills**: Store repo skills in `.agents/skills/` or `.codex/skills/` rather than `~/.codex/skills/`.
- **Per-repo overrides (trusted repos only)**: In trusted repositories, disable unneeded bundled skills, specific skills, or MCP servers in `.codex/config.toml`:
  ```toml
  [skills.bundled]
  enabled = false

  [[skills.config]]
  name = "unused-skill" # or path = ".agents/skills/unused-skill"
  enabled = false

  [mcp_servers.heavy-server]
  enabled = false
  ```

## Cursor (`.cursor/skills/`, `.cursor/rules/*.mdc`, `.cursor/mcp.json`)

- **Project skills**: Put on-demand skills in `.cursor/skills/<name>/SKILL.md` or `.agents/skills/<name>/SKILL.md`.
- **Scoped rules (`.cursor/rules/*.mdc`)**: Set `alwaysApply: false` and choose the attachment mode carefully:
  - **`globs` set** (Auto-Attached): loads only when matching files are in context (0 global noise).
  - **`description` set** (Agent Requested): the description remains in context so the agent can fetch the rule on demand.
  - **Neither set** (Manual `@rule`): 0 tokens until explicitly referenced with `@rule-name`.
- **Project MCPs**: Define repo-specific MCP servers in `.cursor/mcp.json` instead of global user settings.

## Gemini CLI (`.agents/skills/`, `.gemini/settings.json`)

- **Project skills**: Place skills in `.agents/skills/` (takes precedence over `.gemini/skills/`).
- **Disable noisy skills**: Toggle skills per workspace with `gemini skills disable <name>` or interactively via `/skills disable <name> --scope workspace`.
- **Project MCPs**: Configure repo-level `mcpServers` in `.gemini/settings.json` and disable unneeded servers with `gemini mcp disable <name>`.

## Antigravity (`.agents/skills.json`, Plugin MCPs)

- **Cherry-pick repo skills**: Use `.agents/skills.json` (`entries` with `include_only` or `exclude`) to load specific skills from a **repo-local** directory (e.g., `tools/agents/skills`):
  ```json
  {
    "entries": [
      {
        "path": "tools/agents/skills",
        "include_only": ["api-conventions"]
      }
    ]
  }
  ```
  - `include_only` filters only the listed `entries` directory (1 level) and **does not** suppress global skills in `~/.gemini/config/skills/`.
  - Per **One-Way Visibility**, never point `.agents/skills.json` at personal `Locus` paths inside external repositories.
- **MCP scoping**: Antigravity has no project-local `.agents/mcp_config.json`. Keep global `~/.gemini/config/mcp_config.json` minimal (CLI-first) and enable heavy plugin MCPs only for tasks that need them.

## Cross-Harness CLI (`npx skills`, `gh`, `repomix`)

- **Install single skills locally**: `npx skills add` defaults to project-local scope (global only with `-g`). Always pick specific skills with `-s` rather than installing an entire pack:
  ```bash
  npx skills add <owner/repo> -s <skill-name>
  ```
  If a local skill is personal and should not be committed to a shared repo, add its path (e.g., `.agents/skills/<skill-name>/`) to `.git/info/exclude`.
- **Zero-schema CLIs over MCP**: Prefer `gh` and `npx repomix` over heavy MCP servers whenever a 1-line CLI command covers the task with zero schema tokens.

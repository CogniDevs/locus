**English** | [Русский](README.ru.md)

<div align="center">
  <h1 style="border-bottom: none">Locus</h1>
  <p>A Git-first Memory Palace starter pack for AI coding agents (Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI, Windsurf).</p>
  <p>
    <a href="https://github.com/CogniDevs/locus/generate"><img src="https://img.shields.io/badge/Use_This_Template-Private_Repo-2ea44f?style=for-the-badge&logo=github" alt="Use this template" /></a>
    <a href="#quick-start"><img src="https://img.shields.io/badge/Quick_Start-2_min-0969da?style=for-the-badge" alt="Quick Start" /></a>
    <a href="./LICENSE"><img src="https://img.shields.io/github/license/CogniDevs/locus?style=for-the-badge" alt="MIT License" /></a>
  </p>
  <p>
    <a href="#structure-memory-palace">Structure</a> •
    <a href="#quick-start">Quick Start</a> •
    <a href="#built-in-tooling">Tooling</a> •
    <a href="#agent-compatibility">Agents</a>
  </p>
</div>

Clone this repository once, run a 2-minute onboarding interview with your assistant, and give it persistent memory, deterministic BM25 search, self-correction rules, and secret-leak checks. Plain Markdown, JSON, and Python stdlib — no external databases or background services.

> [!WARNING]
> Click **[Use this template](https://github.com/CogniDevs/locus/generate)** -> **Create a new repository (Private)** or clone into a new **private** repository before adding project notes, work conventions, or personal preferences. Do **not** use GitHub's *Fork* button (forks of public repositories cannot be switched to Private).

---

## Structure (Memory Palace)

Locus separates knowledge into isolated layers (*Method of Loci*) instead of loading one large prompt file:

- **Rooms (`hubs/`)**: Per-project or domain routers. The agent loads only the room relevant to the active task.
- **Anchors (`knowledge/`)**: Atomic cards (`cards/`, `gotchas/`, `patterns/`) linked via `related`, `superseded_by`, and `recall_when` triggers, indexed 1:1 in `knowledge/index.json`.
- **Timeline (`journal/`)**: Daily summaries (`YYYY-MM/YYYY-MM-DD.md`) and monthly rollups (`SUMMARY.md`), queried with `--timeline`.
- **Memory (`memory/`)**: Your profile, working preferences, and active focus, populated via `/onboard` and updated on corrections (`Lesson Pass`).
- **Playbooks (`skills/`)**: Reusable workflows (`onboard`, `distill-session`, `skill-craft`, `preflight`, `code-review`, `diagnosing-bugs`, `git-discipline`, `release-notes`, `research`, `humanizer`, `readme-craft`) loaded on demand (see [docs/on-demand-skills.md](./docs/on-demand-skills.md) for per-harness scoping).
- **Entry Route (`AGENTS.md` + shims)**: Keeps boot context compact (`<= 200` lines) and routes lookups through `scripts/search-kb.py`.

---

## Quick Start

1. **Create your own private repository** (click **[Use this template](https://github.com/CogniDevs/locus/generate)** -> **Create a new repository (Private)** on GitHub, then clone it):
   ```bash
   git clone https://github.com/<your-username>/my-locus.git
   cd my-locus
   ```

2. **Verify the scripts** (Python 3.10+, zero external packages):
   ```bash
   python scripts/audit-kb.py --lint
   python scripts/search-kb.py "tiered review" --compact
   ```

3. **Run onboarding (about 2 minutes)**:
   Open the repository in your AI agent (Antigravity, Claude Code, Codex, Cursor, Gemini CLI) and run:
   > `Onboard me and set up my Locus`

   The agent follows `skills/meta/onboard/SKILL.md`, asks 5–6 short questions (language, stack, commit style, active projects), and populates `memory/user-profile.md`, `memory/user-preferences.md`, and your first room in `hubs/`.

4. **Connect globally (optional)**:
   Preview and attach this Locus to `~/.gemini/GEMINI.md` and `~/.claude/CLAUDE.md` with one command:
   ```bash
   python scripts/connect.py           # dry-run preview
   python scripts/connect.py --apply   # apply global pointer
   ```
   External project repos stay completely unaware of `Locus` (**One-Way Visibility**). See [`examples/`](./examples/README.md) for a populated sample room, card, and journal entry.

5. **Everyday conversational triggers** (no slash commands required):
   - *"Distill this session into Locus"* — summarizes decisions, gotchas, and verified results into `journal/` and `memory/active-focus.md`.
   - *"Remember this gotcha"* — creates or updates a card in `knowledge/gotchas/` and `knowledge/index.json`.
   - *"Update my rules so you don't repeat this"* — adds a preference or guardrail to `memory/user-preferences.md`.

---

## Built-in Tooling

### `scripts/search-kb.py`
Deterministic Okapi BM25 search across `knowledge`, `docs`, `skills`, `inbox`, and `journal`:
```bash
python scripts/search-kb.py "<keywords>" --compact          # Step 1: 1-line index (minimal tokens)
python scripts/search-kb.py --timeline 2026-12-03         # Step 2: neighbor days in journal/
python scripts/search-kb.py "<keywords>" --scope knowledge --active-only --json
```

### `scripts/audit-kb.py`
Checks repository integrity and catches context bloat before commits:
```bash
python scripts/audit-kb.py --lint
python scripts/audit-kb.py --strict
```
Validates `knowledge/index.json` parity and graph links (`related`, `superseded_by`, `pinned`, `stale`), thin instruction shims (`<= 8` lines), relative Markdown links, size budgets (`AGENTS.md <= 200`, `SKILL.md <= 250`, cards `<= 220`), stale `inbox/` notes, and accidental secret or key leaks (`audit_secrets`).

### `scripts/upgrade-locus.py`
Pull core updates (new scripts, tests, built-in skills) from upstream `CogniDevs/locus` without overwriting your personal `memory/`, `journal/`, `hubs/`, `knowledge/`, or `AGENTS.md`:
```bash
python scripts/upgrade-locus.py           # dry-run diff preview
python scripts/upgrade-locus.py --apply   # update core files (creates .pre-upgrade.bak backups)
```

---

## Agent Compatibility

| Agent / IDE | Entry Shim | Notes |
| :--- | :--- | :--- |
| **Antigravity** | `GEMINI.md` -> `AGENTS.md` | Subagents (`research`, `browser`), `/compact` |
| **Claude Code** | `CLAUDE.md` -> `AGENTS.md` | Native `@AGENTS.md`, `/compact` |
| **Cursor** | `.cursorrules` -> `AGENTS.md` | Pointer-only rule shim |
| **OpenAI Codex / CLI** | `AGENTS.md` | Native `AGENTS.md` support |
| **Gemini CLI** | `GEMINI.md` / `AGENTS.md` | `.agents/skills/`, `.gemini/settings.json` |

---

## Credits

- **The Home Repo Pattern** by **Matt Pocock** ([aihero.dev/the-home-repo-pattern](https://www.aihero.dev/the-home-repo-pattern)) — dedicated Git repository pattern for agent instructions and memory.
- **Karpathy's LLM Wiki** (`Ingest / Query / Lint`) — treating the knowledge base as an actively maintained wiki.
- **A-MEM** (`arXiv:2502.12110`) & **SleepGate** (`arXiv:2603.14517`) — associative links (`related`) and staleness control (`superseded_by`, `stale`, `pinned`).
- **Anthropic's Effective Context Engineering** — attention budgets and progressive disclosure.

## License

MIT — see [LICENSE](./LICENSE).

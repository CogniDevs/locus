**English** | [Русский](README.ru.md)

# Locus

A portable, Git-first **Memory Palace** for AI coding agents (Antigravity, Claude Code, OpenAI Codex, Cursor, Windsurf).

Clone this repository once, run a 2-minute onboarding interview with your AI assistant, and turn any stateless model into a persistent engineering partner with structured memory, deterministic BM25 search, self-improvement loops, and secret-leak protection.

Zero external databases, zero background daemons, zero lock-in — pure Markdown, JSON, and Python stdlib.

---

## The Memory Palace Architecture

Instead of dumping everything into a monolithic prompt or relying on brittle local databases that break when you switch machines, **Locus** organizes knowledge like a physical Memory Palace (*Method of Loci*):

- **Rooms (`hubs/`)**: Isolated project/domain routers. The agent enters only the room relevant to the active task.
- **Loci / Anchors (`knowledge/`)**: Atomic cards (`cards/`, `gotchas/`, `patterns/`) linked via `related`, `superseded_by`, and optional `recall_when` triggers, indexed 1:1 in `knowledge/index.json`.
- **Chronological Corridor (`journal/`)**: Dated session summaries (`YYYY-MM/YYYY-MM-DD.md`) and monthly rollups (`SUMMARY.md`), searchable via `--timeline`.
- **Personal Memory (`memory/`)**: Your profile, working preferences, and active focus — generated during `/onboard` and updated via `Lesson Pass`.
- **Playbooks (`skills/`)**: Reusable engineering and writing workflows (`onboard`, `distill-session`, `preflight`, `code-review`, `diagnosing-bugs`, `research`, `git-discipline`, `humanizer`) loaded only when needed.
- **Entry Route (`AGENTS.md` + thin shims)**: Keeps boot context tiny (`<= 200` lines) and forces deterministic retrieval via `scripts/search-kb.py`.

---

## Quick Start

1. **Use this template / clone** into your own **private** repository:
   ```bash
   git clone https://github.com/CogniDevs/locus.git my-locus
   cd my-locus
   ```
   *(Make sure your personal fork/clone is **private** before adding work notes or personal preferences.)*

2. **Verify the engine** (Python 3.10+, zero third-party packages):
   ```bash
   python scripts/audit-kb.py --lint
   python scripts/search-kb.py "tiered review" --compact
   ```

3. **Tame your Locus (2-minute setup)**:
   Open the repository in your AI agent (Antigravity, Claude Code, Codex, Cursor) and say:
   > `Onboard me and set up my Locus`

   The agent will run `skills/meta/onboard/SKILL.md`, ask a few short questions (language, stack, commit style, active projects), and populate `memory/user-profile.md`, `memory/user-preferences.md`, and your first room in `hubs/`.

4. **Connect globally (optional)**:
   Point your global agent instructions (e.g., `~/.gemini/GEMINI.md` or `~/.claude/CLAUDE.md`) to your local `Locus` path so every external project can query `scripts/search-kb.py` passively while keeping **One-Way Visibility** (external repos never reference `Locus`).

---

## Built-in Tooling

### `scripts/search-kb.py`
Deterministic Okapi BM25 search across `knowledge`, `docs`, `skills`, `inbox`, and `journal` with 3-step token economy:
```bash
python scripts/search-kb.py "<keywords>" --compact          # Step 1: 1-line index (~minimal tokens)
python scripts/search-kb.py --timeline 2026-12-03         # Step 2: chronological journal neighbors
python scripts/search-kb.py "<keywords>" --scope knowledge --active-only --json
```

### `scripts/audit-kb.py`
Validates repository hygiene and prevents context rot:
```bash
python scripts/audit-kb.py --lint
python scripts/audit-kb.py --strict
```
Checks `knowledge/index.json` parity and graph references (`related`, `superseded_by`, `pinned`, `stale`), thin instruction shims (`<= 8` lines), relative markdown links, `oversized-body` budgets (`AGENTS.md <= 200`, `SKILL.md <= 250`, atomic cards `<= 220`), stale `inbox/` notes, and accidental secret/key leaks (`audit_secrets`).

---

## Harness Compatibility

| Harness | Entry Shim | Notes |
| :--- | :--- | :--- |
| **Antigravity** | `GEMINI.md` -> `AGENTS.md` | Native subagents (`research`, `browser`), `/compact` |
| **Claude Code** | `CLAUDE.md` -> `AGENTS.md` | `@AGENTS.md` auto-include, `/compact` |
| **Cursor** | `.cursorrules` -> `AGENTS.md` | Pointer-only rule shim |
| **OpenAI Codex / CLI** | `AGENTS.md` | Native `AGENTS.md` support |

---

## Credits & Inspiration

- **The Home Repo Pattern** by **Matt Pocock** ([aihero.dev/the-home-repo-pattern](https://www.aihero.dev/the-home-repo-pattern)) — the foundational concept of giving AI agents a dedicated Git repository as their persistent command center and memory.
- **Karpathy's LLM Wiki** (`Ingest / Query / Lint`) — treating the knowledge base as an actively maintained wiki rather than a write-only dump.
- **A-MEM** (`arXiv:2502.12110`) & **SleepGate** (`arXiv:2603.14517`) — associative card linking (`related`) and staleness/interference control (`superseded_by`, `stale`, `pinned`).
- **Anthropic's Effective Context Engineering** — strict attention budgets and progressive disclosure.

## License

MIT — see [LICENSE](./LICENSE).

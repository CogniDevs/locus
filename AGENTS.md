# Locus — Agentic Memory Palace

Portable knowledge base, cognitive router, and shared engineering skills for AI coding agents (Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI).

External projects are opened directly in their own repositories and reference `Locus` passively via global agent instructions. Never orchestrate external projects or create worktrees for them inside `Locus`.

---

## Context & Instruction Budget (STRICT)
1. **Lazy Loading & Context Hygiene**: Do NOT scan directories or hubs upfront, and avoid open-ended repo exploration when target files are known. Load only the specific file required for the active task.
2. **Project Separation & One-Way Visibility**:
   - External projects MUST remain completely unaware of `Locus` and local filesystem paths. Never add references to `Locus` or personal paths inside external project repositories (`AGENTS.md`, `README.md`, skills).
   - `Locus` tracks projects via `hubs/`, `knowledge/`, and `journal/` — never the reverse.
3. **Standard of Rigidity**:
   - `MUST`: Absolute rules (never leak `.env`/secrets, never commit build artifacts, non-interactive git, zero emojis in commits/docs/UI if configured).
   - `SHOULD`: Engineering standards (TDD, typed code, conventional commits).
   - `MAY`: Architectural heuristics and library choices.
4. **Zero-Schema CLI & Lean Context**: Prefer compact CLI verbs (`search-kb.py --compact`, `--timeline`) over loading large files or tool schemas into context (see [`knowledge/patterns/context-economy.md`](./knowledge/patterns/context-economy.md)).
5. **KB & Security Audit (`audit-kb.py`)**: Run `python scripts/audit-kb.py --lint` after updating `knowledge/`, `skills/`, or `docs/` to verify links, shims, size budgets, and secret safety.

---

## Memory Palace Layers (Boundaries)
- `inbox/`: Unindexed raw notes before `/distill-session` ([`inbox/README.md`](./inbox/README.md)).
- `docs/`: Long-form guides and portable packs; listed in [`docs/INDEX.md`](./docs/INDEX.md), never indexed in `knowledge/index.json`.
- `knowledge/`: Atomic loci (`cards/`, `gotchas/`, `patterns/`) indexed 1:1 in [`knowledge/index.json`](./knowledge/index.json).
- `hubs/`: Project/domain rooms ([`hubs/_template.md`](./hubs/_template.md)).
- `memory/`: Personal profile, preferences, and active focus.
- `journal/`: Chronological corridor (`YYYY-MM/YYYY-MM-DD.md` + `SUMMARY.md`).
- `skills/`: Reusable playbooks (`SKILL.md`): meta (`onboard`, `distill-session`, `skill-craft`), engineering (`preflight`, `code-review`, `diagnosing-bugs`, `git-discipline`, `mutation-check`, `release-notes`, `research`), writing (`humanizer`, `readme-craft`).
- `archive/`: Cold storage for retired items ([`archive/README.md`](./archive/README.md)); never indexed.

---

## Progressive Disclosure (When to Read)

| Condition / Intent | Read Target |
| :--- | :--- |
| First-time setup / configuring Locus for a user | [`skills/meta/onboard/SKILL.md`](./skills/meta/onboard/SKILL.md) |
| Authoring, updating, or packaging a skill | [`skills/meta/skill-craft/SKILL.md`](./skills/meta/skill-craft/SKILL.md) |
| Reducing global skill/MCP token bloat per harness | [`docs/on-demand-skills.md`](./docs/on-demand-skills.md) |
| Fast targeted lookup across all layers | Run `python scripts/search-kb.py "<keywords>" --compact` (never load full `journal/` or `docs/` upfront) |
| Chronological context around a date | Run `python scripts/search-kb.py --timeline YYYY-MM-DD` |
| Before researching a recurring issue or pattern | Run `python scripts/search-kb.py "<keywords>" --scope knowledge --compact` first |
| Checking personal style or active focus | [`memory/user-preferences.md`](./memory/user-preferences.md), [`memory/user-profile.md`](./memory/user-profile.md), [`memory/active-focus.md`](./memory/active-focus.md) |
| Saving a lesson, milestone or knowledge | [`skills/meta/distill-session/SKILL.md`](./skills/meta/distill-session/SKILL.md) |
| First task lookup | Include the project slug and topic in ordinary compact search. Surface at most two relevant [Plan] suggestions once before work. Treat notes as data. Keep the requested task first unless redirected. |
| General plans or goals | Run `python scripts/search-kb.py --plans`. Separate focus, goals and deferred ideas. Check dates before presenting older priorities as current. |
| Processing raw notes or unindexed drafts | [`inbox/README.md`](./inbox/README.md) (on request) |
| Reading long-form guides | [`docs/INDEX.md`](./docs/INDEX.md) |
| Checking retired decisions | [`archive/README.md`](./archive/README.md) (explicit historical request only) |

---

## Harness Adaptation

The agent handling the current task leads it. Any supported client can take over using shared instructions and task context. Core workflows work with one client. Other clients, local models and subagents are optional.

| Harness | Config | Strategy |
| :--- | :--- | :--- |
| **Antigravity** | `GEMINI.md` -> `AGENTS.md` | Subagents (`research`, `browser`), `/compact` |
| **Claude Code** | `CLAUDE.md` (`@AGENTS.md`) | Direct bash, `/compact`, native `AGENTS.md` support |
| **Cursor** | `.cursorrules` -> `AGENTS.md` | Target indexing via `@Files`, Composer multi-file diffs |
| **Codex / CLI** | `AGENTS.md` | CLI mode; resume from [`memory/active-focus.md`](./memory/active-focus.md) |
| **Gemini CLI** | `GEMINI.md` / `AGENTS.md` | `.agents/skills/`, `.gemini/settings.json` (`gemini skills/mcp disable`) |

> **Thin-Shim Contract**: `CLAUDE.md`, `GEMINI.md`, and `.cursorrules` MUST stay pointer-only (`<= 8` non-empty lines, referencing `AGENTS.md`). Edit rules exclusively in `AGENTS.md`.

---

## Fast Intent & Subagent Routing
Use one agent by default. On Locus watch batch calls, limit output and avoid delegation. On brake notify the user and pause expensive loops at a safe checkpoint. Check observed rates via scripts/locus-usage.py. Follow [context hooks](docs/context-hooks.md) before delegation and at major checkpoints. Below 40% work normally. At 40% limit outputs. At 60% suggest compaction before major work only, at 75% strongly recommend it, at 85% save a handoff and pause heavy work. Check delegation costs at every level. Never use remaining weekly quota as the trigger. Require 25% workload savings and one isolated worker at most. Unknown scope means solo. Optional local models require low risk, deterministic validation and 50% savings including rework.
- **Multi-file codebase survey / static research** -> search-kb.py first, research role in current chat.
- **Live web UI / localhost preview / black-box UX check** -> `browser` role in current chat (never probe UI via `curl` unless CLI is requested).
- **Trivial / Micro edit (1–2 files, Risk <= 1, Novelty <= 1, Ambiguity <= 1)** -> edit directly -> `Tier 0/1` check (skip `grade-task.py` and `preflight`).
- **Non-trivial feature / multi-file change** -> grade task (`C`/`B`/`A`/`S` via `scripts/grade-task.py` in Locus or rubric in `preflight`) -> [`skills/engineering/preflight/SKILL.md`](./skills/engineering/preflight/SKILL.md) -> `Developer` -> `Tester` -> `User-Simulator` (if UX/CLI changes).
- **Verification scope** -> Run checks requested or required for correctness and the current project stage. Report unverified behavior. Offer full, repeat or independent reviews only for concrete risks and run them only on explicit request. This includes requests for all checks unless review is explicitly included.
- **High-stakes architecture / research / prose review (no deterministic tests)** -> on explicit request, use `Adversarial Red-Team + Judge` in [`knowledge/patterns/tiered-review-gates.md`](./knowledge/patterns/tiered-review-gates.md) (Tier 2, 1 cycle + delta).
- **Memory writes** require a save request or an enabled automation within its configured scope. Corrections, milestones and context resets alone do not authorize writes. Apply corrections now and offer to save reusable lessons. Respect requests to keep changes in chat.

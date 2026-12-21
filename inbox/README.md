# Inbox

Unindexed staging buffer for raw notes, article/video summaries, links, and rough drafts before distillation.

## Rules
- **Naming**: `YYYY-MM-DD-<slug>.md`, UTF-8, no secrets or PII.
- **No Indexing**: MUST NOT be added to [`knowledge/index.json`](../knowledge/index.json).
- **Lazy Loading**: MUST NOT be read on session start; allow short plan previews during targeted task search. Review full notes on request or during [`/distill-session`](../skills/meta/distill-session/SKILL.md).

## Lifecycle
1. Capture raw material into `inbox/YYYY-MM-DD-<slug>.md`.
2. During `/distill-session`, promote durable insights into `knowledge/` (atomic cards) or `docs/` (guides).
3. Delete the processed inbox note or move it to [`archive/`](../archive/README.md) if historical context is needed.

## Optional review

Run `python scripts/inbox-review.py` from the repository root to list top-level Markdown notes, matching text and missing relative inline links. Use `--json` for automation. Review matches manually. No notes are moved or edited.

## Deferred work

Within the first 12 lines, add `Plan: Compare retrieval results` and `Topics: retrieval bm25` on separate lines. Optional `Status: open` or `Status: pending`. Other statuses suppress reminders. Use `Status: done` to close. Ordinary all-scope text search reuses the Inbox scan and highlights up to two matches. Unmarked notes remain searchable. Use `python scripts/search-kb.py --plans` for a short overview, `--plans <topic>` for matching actions, or `--plans --scope inbox` to omit personal goals. No scheduling or automatic edits.

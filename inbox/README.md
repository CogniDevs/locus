# Inbox

Unindexed staging buffer for raw notes, article/video summaries, links, and rough drafts before distillation.

## Rules
- **Naming**: `YYYY-MM-DD-<slug>.md`, UTF-8, no secrets or PII.
- **No Indexing**: MUST NOT be added to [`knowledge/index.json`](../knowledge/index.json).
- **Lazy Loading**: MUST NOT be read on session start; read only on explicit request or during [`/distill-session`](../skills/meta/distill-session/SKILL.md).

## Lifecycle
1. Capture raw material into `inbox/YYYY-MM-DD-<slug>.md`.
2. During `/distill-session`, promote durable insights into `knowledge/` (atomic cards) or `docs/` (guides).
3. Delete the processed inbox note or move it to [`archive/`](../archive/README.md) if historical context is needed.

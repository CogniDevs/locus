# Archive

Cold storage for completed or retired projects, superseded decisions, and outdated notes.

## Structure
- Store items as flat `YYYY-<slug>.md` files, or create subfolders (`projects/`, `notes/`) only when adding the first item (no empty placeholder folders).

## Rules
- **Zero Overhead**: Read only on explicit request for historical context; MUST NOT be loaded on session start or indexed in [`knowledge/index.json`](../knowledge/index.json).
- **De-indexing Protocol**: When moving a card from `knowledge/` into `archive/`:
  1. Remove its entry from [`knowledge/index.json`](../knowledge/index.json).
  2. Update or remove any references in [`AGENTS.md`](../AGENTS.md) and `hubs/*.md`.
  3. Run `python scripts/audit-kb.py` to verify integrity.

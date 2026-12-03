# Chronological Corridor (`journal/`)

Daily session summaries live in `journal/YYYY-MM/YYYY-MM-DD.md` so future sessions recover **why** decisions were made, not just what files changed.

## Entry Format
Use `scripts/auto-log.py` (`--decision`, `--summary`, `--gotcha`, `--verified`) or append directly:

```markdown
# YYYY-MM-DD

## <Topic>
Keywords: tag1, tag2, tag3

- **Decisions & Rationale**:
  - Why this approach was chosen and what alternatives were rejected.
- **Changes**:
  - Concrete files, commits, or behaviors added/modified.
- **Gotchas / Corrections**:
  - Pitfalls encountered or user corrections applied.
- **Verified**:
  - Exact commands run and observed results.
```

## Monthly Rollup
At the end of the month (or when >10 daily files accumulate), distill `journal/YYYY-MM/*.md` into `journal/YYYY-MM/SUMMARY.md` and promote recurring patterns/gotchas to `knowledge/`.

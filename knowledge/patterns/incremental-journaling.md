# Checkpoint-Driven Incremental Journaling Protocol

[MUST] Never rely solely on end-of-session memory to record milestones. Log incrementally so progress survives context compaction, crashes, or session resets.

## When to Log
1. **Major Milestone**: After completing a feature, passing a test suite, or resolving a tricky bug.
2. **Pre-Compaction / Reset**: Immediately before `/compact` or switching to a fresh session.
3. **Lesson Pass**: Immediately when the user corrects an approach or reveals a durable preference.

## Format (`journal/YYYY-MM/YYYY-MM-DD.md`)
```markdown
# YYYY-MM-DD

## <Topic>
Keywords: tag1, tag2, tag3

- Concise summary of changes, architectural decisions, and verified results.
```

## Monthly Rollup
At the end of the month (or when >10 daily files accumulate in `journal/YYYY-MM/`), distill key outcomes into `journal/YYYY-MM/SUMMARY.md` and promote recurring patterns or gotchas into `knowledge/`.

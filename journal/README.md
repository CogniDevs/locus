# Chronological Corridor (`journal/`)

Daily session summaries live in `journal/YYYY-MM/YYYY-MM-DD.md` so the agent remembers **when** decisions happened without keeping bloated chat transcripts.

## Entry Format
```markdown
# YYYY-MM-DD

## <Topic>
Keywords: tag1, tag2, tag3

- Concise summary of what changed, decisions made, and verification results.
```

## Monthly Rollup
At the end of a month (or when >10 daily files accumulate), distill `journal/YYYY-MM/*.md` into `journal/YYYY-MM/SUMMARY.md` and promote recurring patterns/gotchas to `knowledge/`.

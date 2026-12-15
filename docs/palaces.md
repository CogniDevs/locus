# Activity palaces (experimental v1)

Use a hub for project navigation. Add an activity only when work needs different local
rules or selection criteria. No setup is required for ordinary search.

Create palaces/lab/INDEX.md with the goal, local constraints and next action.
Add palaces/lab/palace.json with the following metadata.

```json
{"version":1,"id":"lab","summary":"Experiment design","aliases":["experiments"],"uses":{"lab-plan":["core/research"]}}
```

Add palaces/lab/skills/lab-plan/SKILL.md with this minimal content.

```markdown
---
name: lab-plan
description: Design a reproducible experiment with a control and a stopping rule.
---

State the hypothesis and select a control. Consult core/research for sources when needed.
```

Run these commands from the root.

```sh
python scripts/audit-kb.py --strict
python scripts/search-kb.py "lab/lab-plan" --palace lab --compact --explain
python scripts/search-kb.py "core/research" --palace lab --json
```

- Select one activity explicitly per request. Read only its INDEX and the selected skill.
  Summaries and aliases are hints for humans. No automatic activation or dependency execution.
- Use lowercase ASCII slugs and prefix local skill names with the activity ID and a hyphen.
  Keep uses optional. It maps local names to existing core IDs only. No nested inheritance.
- Global MUST rules always apply. Keep drafts in work/ and explicitly review any promotion to
  shared knowledge. Do not copy them into global session notes. Never put secrets in the tree.
- Scoped queries search shared knowledge and skills plus selected skills before scoring.
  Global docs, inbox, journal, other activities and work files are excluded. Normal search
  without the flag keeps its original scope. Explain writes to stderr.
  A query consisting entirely of two lowercase slugs separated by a slash is a skill ID.
  Foreign prefixes fail closed. Add descriptive words to search for a literal path.
- Use only relative Markdown links within the activity or to core skills and knowledge.
  Run strict audit before use. No symlinks or junctions. Search filtering is not access control.
  Keep sensitive data outside shared checkouts and use a fresh session when confidentiality changes.
- To opt out, omit the flag. Existing hubs, global skills, client setup and hooks remain unchanged.

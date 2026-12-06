---
name: distill-session
description: Distills insights, gotchas, and session outcomes into memory/ and knowledge/ without context bloat
---

# /distill-session

Run incrementally upon completing major milestones, before merging a worktree, before `/compact`, at the end of a session, or **immediately on a user correction (Lesson Pass)**.

## Lesson Pass (Immediate Trigger on Correction)
When the user corrects the agent ("wrong approach", "don't do X", "we do Y instead", or points out a broken step):
- **Preference / workflow rule**: update `memory/user-profile.md` or `memory/user-preferences.md` right away, replacing/removing any contradicted rule.
- **Outdated skill or gotcha**: if an existing `SKILL.md` or `knowledge/` card was used and missed a step or edge case, **patch that file in place** rather than creating a duplicate; only create a new `knowledge/gotchas/<slug>.md` if no existing card covers it.
- **Review checklist block**: when a recurring bug, edge case, or review miss is captured (not already enforced by linters/typecheckers), also patch the matching block in `skills/engineering/code-review/blocks/` (`core.md` or stack block) **in place** with a concise check item.

## Protocol
1. **Process Inbox (Optional)**: If `inbox/` contains raw notes, distill durable insights into `knowledge/` (atomic cards) or `docs/` (long-form guides), then delete the processed note or move it to `archive/`.
2. **Update Active Focus**: Write a 3–5 line update to `memory/active-focus.md` summarizing the current milestone and next step.
3. **Record Journal**: Append a `## <Topic>` section to `journal/YYYY-MM/YYYY-MM-DD.md` (directly or via `python scripts/auto-log.py`) with `Keywords: tag1, tag2, ...` and 4 concise blocks so future sessions recover full reasoning: `Decisions & Rationale` (why + rejected options), `Changes` (files/commits), `Gotchas / Corrections`, and `Verified` (commands + results).
4. **Capture & Link Knowledge (Memory Palace / A-MEM Pattern)**:
   - Run `python scripts/search-kb.py "<keywords>" --scope knowledge --compact` first to see if a relevant locus already exists.
   - If an existing card covers the topic, update/enrich it rather than creating a duplicate; if a new finding invalidates an older card, mark the old entry in `knowledge/index.json` with `"status": "superseded"` and `"superseded_by": "<new-id>"` and add a note at the top of the old card.
   - Otherwise create and register the card in one step with `python scripts/add-locus.py --kind <cards|gotchas|patterns> --slug <slug> --title "<title>" --domain <room> --level <MUST|SHOULD|MAY> --tags "<tags>" --recall-when "<triggers>"`, then fill in the body concisely.
5. **Update User Profile (When Relevant)**: If the session revealed new learning gaps, goals, or collaboration preferences, update `memory/user-profile.md` concisely. Avoid editing `AGENTS.md` mid-session unless essential, to preserve prompt prefix caching (`memory/user-profile.md` is lazy-loaded, and Lesson Pass corrections are an explicit exception).
6. **Monthly Rollup (When Month Ends / >10 Daily Logs)**: Periodically distill `journal/YYYY-MM/*.md` into a concise `journal/YYYY-MM/SUMMARY.md` (key milestones, decisions, promoted cards), promote recurring gotchas to `knowledge/`, mark unconfirmed/outdated non-`pinned` cards as `stale` or `superseded`, and review skills for obsolete model workarounds.
7. **Audit KB Integrity**: Run `python scripts/audit-kb.py --lint` and confirm `PASS` before finishing.

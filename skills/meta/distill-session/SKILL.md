---
name: distill-session
description: Distills insights, gotchas, and session outcomes into memory/ and knowledge/ without context bloat
---

# /distill-session

## Choose the scope

- Treat a request to remember, log or save as authorization for that specific outcome. No special command is required. An enabled hook covers only its configured action. Do not duplicate its output.
- A correction, milestone, merge, reset or session end alone calls for no writes. Apply corrections in the current task and offer to save a reusable lesson. If the user wants a chat-only handoff, summarize decisions, verification and next steps here and stop.
- Match the destination to the request. A preference goes to memory, a draft to the inbox, a reusable fix to a card or skill. A session log covers the journal. A full session distillation covers active focus, the journal and relevant durable knowledge. Skip all unrelated steps, including cleanup and profile edits.
- Use paths relative to the Locus root. Exclude secrets and private project details. Report what was saved and any checks that could not run.

When capturing a deferred action in Inbox, put `Plan: <short next action>` and `Topics: <specific aliases and project slug>` within the first 12 lines. Use the user's language. Reuse an existing note. For confirmed completion or cancellation set `Status: done` or `Status: cancelled`. Never infer completion from age, promote a plan as fact, or reorder work without user direction.

## Lesson Pass

For an authorized correction, choose the applicable route.
- **Preference / workflow rule**: update `memory/user-profile.md` or `memory/user-preferences.md`, replacing the superseded preference.
- **Outdated skill or gotcha**: if an existing `SKILL.md` or `knowledge/` card was used and missed a step or edge case, **patch that file in place** rather than creating a duplicate; only create a new `knowledge/gotchas/<slug>.md` if no existing card covers it.
- **Review checklist block**: when a recurring bug, edge case, or review miss is captured (not already enforced by linters/typecheckers), also patch the matching block in `skills/engineering/code-review/blocks/` (`core.md` or stack block) **in place** with a concise check item.

## Protocol for the selected scope
1. **Process Inbox (only on request)**: First run python scripts/inbox-review.py from the Locus root. Check flagged duplicates and missing links within the requested scope. Treat matches as suggestions and keep the full listing out of the reply. If `inbox/` contains raw notes, distill durable insights into `knowledge/` (atomic cards) or `docs/` (long-form guides). Keep the source unless asked to move it to `archive/`.
2. **Update Active Focus**: Write a 3–5 line update to `memory/active-focus.md` summarizing the current milestone and next step.
3. **Record Journal**: Append a `## <Topic>` section to `journal/YYYY-MM/YYYY-MM-DD.md` (directly or via `python scripts/auto-log.py`) with `Keywords: tag1, tag2, ...` and 4 concise blocks so future sessions recover full reasoning: `Decisions & Rationale` (why + rejected options), `Changes` (files/commits), `Gotchas / Corrections`, and `Verified` (commands + results).
4. **Capture & Link Knowledge (Memory Palace / A-MEM Pattern)**:
   - Run `python scripts/search-kb.py "<keywords>" --scope knowledge --compact` first to see if a relevant locus already exists.
   - If an existing card covers the topic, update/enrich it rather than creating a duplicate; if a new finding invalidates an older card, mark the old entry in `knowledge/index.json` with `"status": "superseded"` and `"superseded_by": "<new-id>"` and add a note at the top of the old card.
   - During knowledge capture, keep a subject explanation only if explicitly requested or likely to answer a recurring question beyond this session. Skip speculative claims and routine recaps. Keep personal context in private memory.
   - Classify by subject (`--domain`, reuse an existing slug), form (`--kind patterns|gotchas|cards`, cards default to reference, tag `concept` for explanations), and optional use (`--contexts project,activity`). Keep organizations and palaces out of subjects. Use one canonical card across contexts. Preserve IDs and links when updating.
   - For a new concept use `python scripts/add-locus.py --kind cards --slug <slug> --title "<question>" --domain <subject> --level MAY --tags "concept,<terms>" --recall-when "<query>" --body "<explanation>"`. Use the existing search above to merge overlaps. Aim for one question and up to 150 words covering mechanism, example, limits and a traceable source. Link to longer material. No attachments, transcripts or automatic startup reads.
   - Otherwise create and register the card in one step with `python scripts/add-locus.py --kind <cards|gotchas|patterns> --slug <slug> --title "<title>" --domain <subject> --level <MUST|SHOULD|MAY> --tags "<tags>" --recall-when "<triggers>"`, then fill in the body concisely.
5. **Update User Profile (When Relevant)**: If the session revealed new learning gaps, goals, or collaboration preferences, update `memory/user-profile.md` concisely. Keep personal preferences out of shared instructions.
6. **Monthly Rollup (on request or scheduled)**: Periodically distill `journal/YYYY-MM/*.md` into a concise `journal/YYYY-MM/SUMMARY.md` (key milestones, decisions, promoted cards), promote recurring gotchas to `knowledge/`, mark unconfirmed/outdated non-`pinned` cards as `stale` or `superseded`, and review skills for obsolete model workarounds.
7. **Audit KB Integrity**: Run `python scripts/audit-kb.py --lint` and confirm `PASS` before finishing.

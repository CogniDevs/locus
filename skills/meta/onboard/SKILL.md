---
name: onboard
description: Interactive 2-minute interview to personalize Locus for a new user (memory/, hubs/, AGENTS.md)
---

# /onboard — Tame Your Locus

Run when a user clones `Locus` for the first time or asks to configure their Memory Palace.

## Protocol
1. **Verify Baseline**: Run `python scripts/audit-kb.py --lint` to confirm the clean starter state.
2. **Ask 5–6 Concise Questions** (in a single turn or via `ask_question` if available — do not interrogate):
   - Preferred communication language (and code/commit language).
   - Primary role and tech stack (e.g., TypeScript/React, Python/ML, Go/Infra).
   - Active projects or domains to create initial rooms for in `hubs/`.
   - Commit style preference (Conventional Commits, imperative, or custom) and emoji policy.
   - Any strict workflow guardrails (e.g., TDD required, never auto-push, private vs public rules).
3. **Populate Personal Memory**:
   - Update [`memory/user-profile.md`](../../../memory/user-profile.md) and [`memory/user-preferences.md`](../../../memory/user-preferences.md) with concise bullet points.
   - Update [`memory/active-focus.md`](../../../memory/active-focus.md) with the user's immediate goal.
4. **Create First Room(s)**:
   - For each active project/domain mentioned, copy [`hubs/_template.md`](../../../hubs/_template.md) to `hubs/<slug>.md` and fill in stack, commands, and conventions.
   - Add a routing row in [`AGENTS.md`](../../../AGENTS.md) under `Progressive Disclosure`.
5. **Connect Globally (Optional)**: Offer to run `python scripts/connect.py --target all --apply` (preview first with `python scripts/connect.py`) so external project repos can query this Locus passively.
   - **Harness Setup (Optional)**: See [docs/auto-save-hooks.md](../../../docs/auto-save-hooks.md) for session auto-save hooks and [docs/on-demand-skills.md](../../../docs/on-demand-skills.md) for keeping skills/MCPs on-demand.
6. **Remind Privacy**: Remind the user to keep their personal `Locus` remote **private** (created via *Use this template* or private clone, never a public Fork) before logging real work notes or project details.
7. **Share Everyday Triggers**: Briefly show 3 natural phrases they can use anytime without slash commands (e.g., *"Distill this session into Locus"*, *"Remember this gotcha"*, *"Update my rules so you don't repeat this"* — or their equivalent in the user's language).
8. **Final Audit**: Run `python scripts/audit-kb.py --lint` and confirm `PASS`.

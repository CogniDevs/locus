# Pattern: Accessibility & UI Invariants (WCAG 2.2 AA)

- **Level**: `[SHOULD / STANDARD]`
- **Tags**: `accessibility`, `ui`, `a11y`, `keyboard`, `contrast`, `wcag`

## Problem
Custom-drawn and web UIs frequently ship with invisible keyboard traps, missing focus restoration on dialogs, low-contrast controls, drag-only interactions, and mouse-only hover highlights that break screen readers and keyboard navigation.

## Protocol

### 1. Core UI Invariants
- **Keyboard & Focus**: Every action works via keyboard without traps (except freehand drawing). `Esc` closes popups/dialogs and restores focus to the trigger. Navigation moves *real* focus (not just a visual highlight), visible in both light and dark themes.
- **Name, Role, State**: Every control exposes its role, a translated accessible name starting with its visible label, and its current state (`checked`, `pressed`, `selected`, `expanded`, `disabled`).
- **Spoken Feedback**: State changes happening away from focus (`Saved`, shortcut toggles, result counts, errors) announce via a live region.
- **Contrast & Signals**: Text >= 4.5:1, controls and focus indicators >= 3:1 in all themes. Color is never the sole signal.
- **Non-Drag Alternatives & Target Size**: Any drag interaction (except freehand drawing) has a non-drag alternative. Interactive targets are at least 24x24 points (or have equivalent spacing).

### 2. Known-Failures Checklist (Every UI PR)
- Focus left behind an open menu or modal, allowing keystrokes to leak into the background document.
- Dialog fails to take focus on open, fails to restore it on close, or leaves background controls reachable.
- Editable surface reported to assistive tech as read-only.
- Painted rows, tiles, or handles missing accessibility nodes or sharing identical names.
- Platform-wrong shortcut text in accessible names (e.g., macOS `⌘V` shown on Windows).

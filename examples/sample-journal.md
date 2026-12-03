# 2026-12-01

## Auth Token Refresh Fix
Keywords: acme-api, auth, vitest, timers, gotcha

- **Decisions & Rationale**:
  - Serialized concurrent refresh calls via a shared in-flight promise instead of adding a distributed Redis lock (single-node API, lower complexity).
- **Changes**:
  - Fixed race condition in `src/auth/refresh.ts` when concurrent requests trigger token rotation.
  - Captured timer gotcha in `knowledge/gotchas/vitest-fake-timers.md`.
- **Gotchas / Corrections**:
  - `vi.advanceTimersByTime()` froze async retry loops under fake timers; switched to `vi.advanceTimersByTimeAsync()`.
- **Verified**:
  - `npm test -- src/auth/refresh.test.ts` passed (6/6 tests).

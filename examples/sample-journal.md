# 2026-12-01

## Auth Token Refresh Fix
Keywords: acme-api, auth, vitest, timers, gotcha

- Fixed race condition in `src/auth/refresh.ts` when concurrent requests trigger token rotation.
- Added regression test using `vi.advanceTimersByTimeAsync()`.
- Captured timer gotcha in `knowledge/gotchas/vitest-fake-timers.md`.

# Gotcha: Vitest Fake Timers with Native Promises

- **Context**: Testing retry backoff in Node.js services.
- **Root Cause**: `vi.useFakeTimers()` freezes `setTimeout`, so awaiting a retry loop without `vi.runAllTimersAsync()` hangs the test until timeout.
- **Fix**: Always advance timers asynchronously (`await vi.advanceTimersByTimeAsync(1000)`) instead of synchronous `vi.advanceTimersByTime()`.

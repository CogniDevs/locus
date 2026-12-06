# Core Review Block (Universal Baseline)

Always-on checklist for any code change. Skip anything already enforced by the repo's linters, formatters, or typecheckers.

## 1. Logic & Edge Cases
- [ ] Boundary values handled (`0`, negative, max/overflow, empty string/collection, `null`/`undefined`).
- [ ] Exceptions and errors are not silently swallowed; failure paths leave state consistent.
- [ ] Resources, streams, file handles, locks, and subscriptions are deterministically closed/cleaned up.
- [ ] Async/concurrent flows avoid race conditions, stale closures, and duplicate requests (idempotency/cancellation where needed).

## 2. AppSec & Hygiene
- [ ] Untrusted inputs are validated/sanitized at boundaries (no SQL, command, path-traversal, or XSS injection).
- [ ] Authn/authz checks are enforced on every protected action or endpoint.
- [ ] No secrets, tokens, credentials, PII, or debug `console.log`/print statements in code, logs, or error responses.

## 3. Design & Maintainability
- [ ] No duplicated logic across hunks or files; shared helpers are cohesive and single-purpose.
- [ ] Explicit types and runtime/type guards are used at boundaries instead of blind type assertions.
- [ ] No dead code, unused abstractions (YAGNI), or unrequested scope creep outside the task spec.

## 4. Contracts & Verification
- [ ] Public APIs, schemas, and persisted state remain backward-compatible (or migrations/docs are updated).
- [ ] User-facing error messages are clear, accurate, and actionable.
- [ ] Tests cover happy path, boundary cases, and negative/failure cases without weakening assertions.

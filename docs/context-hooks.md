# Context budget hooks

Run `python scripts/install-context-hooks.py` to preview. Add `--apply` to install for the current user. Repeat `--client codex`, `--client antigravity`, `--client gemini`, `--client claude`, `--client cursor` or `--client opencode` to select clients. Use one trusted Locus checkout. The installer copies a snapshot into ~/.locus/context-hooks. Reinstall after review when updating. Restart clients and review new hooks in Codex /hooks or Review hooks. Keep native permission checks enabled. Existing files have adjacent timestamped backups. To undo, restore the corresponding backup if unchanged since installation or remove only Locus entries and the locus-context.js plugin.

| Client | Context warning | Delegation |
| --- | --- | --- |
| Codex | UserPromptSubmit, recent token event | PreToolUse, scoped estimate |
| Claude Code | UserPromptSubmit, last assistant usage | PreToolUse, conservative deny |
| Antigravity | PreInvocation, rough transcript character count / 3 | PreToolUse, invoke_subagent |
| Gemini CLI | BeforeAgent, available message tokens | BeforeTool, known agent names |
| Cursor | postToolUse, transcript estimate | experimental preToolUse for named tools |
| OpenCode | message.updated and system transform, model limit | plugin rejects task |

Below 40% work normally. At 40% limit outputs. At 60% suggest compaction before major work only, at 75% strongly recommend it, at 85% save a handoff and pause heavy work. Check delegation costs at every level. Thresholds refer to the active window. For preflight, 5 or more model calls or 10000 or more new tokens count as major. A major forecast crossing 60% triggers early advice. Only current usage triggers 75% and 85%. These are agent instructions, not forced interruptions. Emit one notice per band.

Codex uses last token_count and model window. Other Python adapters prefer reported window sizes or ~/.locus/context-windows.json keyed by client then model, with "*" as optional default, e.g. {"antigravity":{"example-model":128000}}. Without a reported or configured size they use an explicitly approximate 200000-token reference. Antigravity and Cursor estimate three characters per token, extrapolating a bounded transcript sample. Old history may remain after compaction. OpenCode uses in-memory events and the experimental system transform, so warnings require fresh usage after restart. Weekly allowance is never read for routing. For context only the latest 512 KiB are inspected. Estimates may lag, especially after compaction. Missing telemetry suppresses warnings and rejects matched delegation. Session hashes, warning levels and rolling counters are stored in ~/.cache/locus-context. Hooks cannot cover unreported tools, nested shell commands, disabled hooks or client failures. They do not enforce billing or count calls inside a worker.

Prefer deterministic scripts. In Codex use `python scripts/route-cost.py CALLS GROWTH` before delegating. Only for isolated-candidate with independent benefit and permitted delegation, use fork_turns=none and begin the message with e.g. `[locus calls=6 growth=5000] ` using actual estimates. Limit the brief to 2000 characters and the reply to 300 words. No nested work. One ticket per prompt. The score compares repeated context plus cumulative new tokens with a 16k worker baseline, two parent calls and 4k handoff. Require 25% savings. These are heuristics, not a price prediction. No ticket when isolation is unknown.

Optional local inference requires low-risk verifiable work, an available suitable model, faster completion and 50% savings including review and expected rework. Use --local and --verify in equivalent workload units. Validate a small sample and check outputs against originals. No provider dependency. Local model selection remains an instruction.

Test with `python scripts/test-context-hooks.py`. Test actual integration after client upgrades. See [Codex](https://developers.openai.com/codex/hooks/), [Claude](https://code.claude.com/docs/en/hooks), [Antigravity](https://antigravity.google/docs/hooks), [Gemini](https://geminicli.com/docs/hooks/reference/) and [OpenCode](https://opencode.ai/docs/plugins/).

## Rolling usage monitor

The installed hooks sample local events on demand without a daemon. Run `python scripts/locus-usage.py` for observed 5 and 15 minute totals by client, or append a client name. A zero event count means no samples. Averages divide by the full interval. Results cover observed sessions only. This does not read account credentials or contact providers.

* Codex uses last_token_usage, subtracts cached input, keys on the cumulative token counter, and checks up to 24 recent session headers per day for direct children. Claude includes cache writes and checks up to 16 subagent files. Direct worker counts are a subset of the totals. Other adapters do not infer worker identity.
* Antigravity prefers transcript_full.jsonl and per-step counters including cache reads. Gemini uses message token metadata. Cursor requires a timestamp, message ID and compatible usage fields. Missing counters never create consumption from transcript length. OpenCode sends completed message counters to the Python collector via stdin.
* User prompts and tool completions trigger checks where supported. Antigravity samples before invocation, Cursor after tools, OpenCode on message events. One MiB per source is sampled. Truncated JSON, older records and delayed writes can leave gaps. Context pressure is independent of token throughput.
* Local SQLite in ~/.cache/locus-context/usage.sqlite retains numeric counters, client, time, worker flag and hashed event keys. Rows older than 15 minutes expire on the next invocation. Re-reading an event updates maxima without adding another call. No prompt bodies or raw paths are stored.
* Five-minute workload = fresh input + 0.1 × cached input + 4 × output. These are tunable heuristics in locus-usage.py, not pricing. At least three samples and 80k units are required. Watch at 200k or 2.5 times the mean of the preceding two intervals when that mean is at least 20k. Within watch, brake at 400k or three worker events. Both suppress matched delegation and request shorter batched work. Brake asks the agent to notify the user and pause costly loops. Recovery follows the rolling window. No automatic compaction or process kill.
* Test with `python scripts/test-locus-usage.py`. Review changes to hook definitions in client settings. Reinstall from only one checkout.

Reference designs reviewed: [Quotty quota windows](https://github.com/confeden/Quotty/blob/HEAD/src/providers/codex.rs), [Antigravity context breakdown](https://github.com/yuhuan-dev/antigravity-usage-monitor/blob/HEAD/sidecars/panel/backend/metrics/context.mjs), [step deduplication](https://github.com/AGI-is-going-to-arrive/Antigravity-Context-Window-Monitor/blob/HEAD/src/cli-usage-scanner.ts). Independent implementation.

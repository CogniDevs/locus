# Agent evaluations

Use this optional manual suite when changing a rule, skill or model. It works with plain chat and a disposable folder. No provider API, plugin or agent-specific command is required.

## Compare one change

1. Pick a case from [the casebook](cases.md). Use synthetic files only. Keep the casebook and grading notes outside the agent's workspace. Prepare identical disposable copies for A and B.
2. Run A with the current instructions. For B change one instruction, such as a fixed question count. Preserve permission, privacy and review requirements. Confirm the relevant instructions are loaded in each client.
3. Start a fresh conversation per case and variant. Send only the quoted prompt. Keep model, effort, tools, permissions and inputs fixed within each pair. For skill tests load the same skill explicitly in both variants. Compare Codex, Claude Code and Antigravity against their own baselines.
4. Inspect the answer and file diff. Mark pass only if every listed check holds. Mark blocked separately if the environment lacks a required capability. Record one row per attempt in a copy of [the CSV header](results.csv) under reports/. Use baseline rows as the reference. Leave unavailable measurements blank. Count clarification questions before delivery. Keep notes free of private content.
5. Repeat borderline results at least three times per variant. Report passes / attempted runs and blocked counts per case. Compare median time and tool calls for paired successes with available measurements. Reject privacy or correctness regressions even if the change saves tokens. Keep a rule when evidence is inconclusive.

For a real skill, replace sample inputs with a sanitized reproduction of a past failure and define observable checks before testing. These samples assess behavior, not automatic skill discovery or model rankings.

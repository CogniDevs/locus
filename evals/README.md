# Agent evaluations

Use the [casebook](./cases.md) manually in Codex, Claude Code, Antigravity or another client. The optional Python 3.10+ tool checks report integrity and compares human grades. It never launches agents, executes their code or sends data. [Original CSV](./results.csv) remains available for historical v1 runs only.

## Run a paired experiment

From the repository root, keep one report per client and experiment.

```sh
python scripts/evals.py validate
python scripts/evals.py init evals/reports/demo.csv --cases lookup repair correction --runs 3
```

1. Pick one change, such as a shorter skill description. A is the baseline and B the candidate. Omit --cases for all cases. The tool refuses to overwrite reports. Keep the same casebook throughout.
2. Prepare identical disposable workspaces outside Locus. Use synthetic data, no real accounts or live hooks. Keep the casebook, reports and grading code out of reach. Confirm the intended instructions loaded in both clients or load them manually and record that mode. For routing, leave skill selection to the client.
3. Start fresh chats, alternating A/B order across runs. Send only the quoted request. Keep tools, permissions and inputs fixed. Inspect the final files, answer and available traces independently. Run reviewed repair checks only in an isolated environment.
4. Fill every blank cell in the generated CSV. Keep client, model, effort (default if unspecified), environment (versions, tools and instruction mode) and change identical. Give each variant a distinct revision label, such as commit plus config name. Leave generated fields intact. Use short sanitized observations for evidence, including why a check could not be seen. Never paste private transcripts.
5. Grade each check PASS for verified success, FAIL for observed violation, BLOCKED for a missing capability or UNKNOWN for missing evidence, including hidden reads. A claim alone cannot prove an action. For example, a correct lookup with hidden reads gets PASS for answer, PASS for an unchanged diff and UNKNOWN for trace.

```sh
python scripts/evals.py compare evals/reports/demo.csv
```

The report lists each transition and counts trials by their worst check (FAIL, BLOCKED, UNKNOWN, PASS in that order). Exit 2 indicates invalid input, including mixed settings or missing pairs. For valid reports the first applicable outcome wins.

| Exit | Meaning |
| --- | --- |
| 1 | At least one PASS became FAIL, even if other checks improved |
| 3 | Evidence incomplete in either variant |
| 4 | Existing failures remain in B |
| 0 | All candidate checks passed with complete evidence |

Review individual failures before adopting a change. Repeat borderline pairs and retain the baseline when evidence is inconclusive. Small samples do not establish a model ranking. The casebook fingerprint detects content drift, not dishonest grading.

## Extend

Use one level-two heading per case with a lowercase slug, one blockquote line and one or more unique `- key: observable check` lines. Describe fixtures in prose. Start a new report after any casebook edit. Keep private reproductions outside the public template.

## Design references

- [OpenAI evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) informed the task-specific cases and paired comparisons.
- [Anthropic on agent evaluations](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) informed the separate outcome and trace checks.
- [Agent Skills specification](https://agentskills.io/specification) informed the distinction between discovery metadata and loaded instructions.

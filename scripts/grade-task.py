"""Deterministic task complexity & domain router for Locus workflows."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Callable
from dataclasses import dataclass

CONTEXT_MULTIPLIERS: dict[str, float] = {
    "personal": 1.0,
    "oss": 1.2,
    "work": 1.4,
}

TASK_KINDS: tuple[str, ...] = ("code", "research", "infra", "docs")

PROFILE_BANDS: list[tuple[float, str, str, str]] = [
    (2.20, "C", "micro", "Micro / Routine"),
    (4.50, "B", "standard", "Standard"),
    (7.50, "A", "complex", "Complex / Critical"),
]
HIGH_STAKES_BAND = ("S", "high_stakes", "High-Stakes / System-Wide")

CHECKLIST_MODES: dict[str, str] = {
    "micro": "Skip checklist assembly (Tier 1 linters/tests only)",
    "standard": "On request: inline from git diff (blocks/ + reuse relevant lookup, 5-8 items, no extra subagent)",
    "complex": "On request: from git diff (blocks/ + reuse relevant lookup)",
    "high_stakes": "On request: from git diff (blocks/ + reuse relevant lookup)",
}


@dataclass(frozen=True)
class Playbook:
    prep: str
    tooling: str
    gates: tuple[str, ...]


PLAYBOOKS: dict[str, dict[str, Playbook]] = {
    "code": {
        "micro": Playbook("Skip preflight; edit directly", "Editor + nearest linter/test", ("Tier 0/1 (linter + nearest check)",)),
        "standard": Playbook("Scope, Non-goals & 3-5 test cases", "Check test runner & linter before Build", ("Tier 1 Tester",)),
        "complex": Playbook("Full preflight (Refs, search-kb, Decision Ladder, Pre-Mortem, test scenarios)", "Batched Phase Tooling Check", ("Tester",)),
        "high_stakes": Playbook("Full preflight + milestone Plan + PoC if needed + worktree (if multi-file git)", "Batched Phase Tooling Check + fallback", ("Phase checkpoints", "Tester")),
    },
    "research": {
        "micro": Playbook("Skip preflight; targeted rg / search-kb lookup", "Local search only", ("Cite exact file:line",)),
        "standard": Playbook("Define research questions & primary sources", "Check search CLI (search-kb, rg, gh)", ("Cross-check 2+ primary sources",)),
        "complex": Playbook("search-kb + targeted read-only research", "Batched parser/analyzer check", ("Evidence audit (file:line + spot-check)",)),
        "high_stakes": Playbook("Structured research brief + scope alignment Qs", "Batched Phase Tooling Check", ("Per-phase checkpoints",)),
    },
    "infra": {
        "micro": Playbook("Skip preflight; edit config/manifest directly", "Syntax/schema linter", ("Diff + local lint",)),
        "standard": Playbook("Rollback note + --dry-run / plan check", "Verify infra CLI (--dry-run / diff)", ("Dry-run verification", "Post-apply smoke check")),
        "complex": Playbook("Pre-Mortem (blast radius, secrets, idempotency) + rollback plan", "Batched CLI/creds/staging check", ("Dry-run", "Post-apply smoke check")),
        "high_stakes": Playbook("Plan approval + backup/snapshot + staged rollout + rollback drill", "Batched parity & fallback check", ("Per-phase checkpoints", "Dry-run")),
    },
    "docs": {
        "micro": Playbook("Skip preflight; edit text directly", "Markdown/link check", ("Verify relative links",)),
        "standard": Playbook("Target audience + concise outline", "Check linter / audit-kb", ("Two-Pass polish (humanizer + links)",)),
        "complex": Playbook("Primary references + search-kb + counter-arguments", "Batched doc/diagram validator check", ("Two-Pass polish", "Primary-source fact/link audit")),
        "high_stakes": Playbook("Outline approval + primary-source audit + alignment Qs", "Batched Phase Tooling Check", ("Per-phase checkpoints", "humanizer")),
    },
}


def _dedup_join(items: list[str]) -> str:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return " + ".join(out)


def _parse_kinds(kind_arg: str) -> list[str]:
    kinds = [k.strip() for k in kind_arg.split(",") if k.strip()]
    if not kinds or any(k not in PLAYBOOKS for k in kinds):
        raise ValueError(f"kind must be comma-separated values from {TASK_KINDS}")
    return list(dict.fromkeys(kinds))


def grade_task(
    scope: int,
    risk: int,
    novelty: int,
    ambiguity: int = 0,
    coupling: int = 1,
    multiplier: float = 1.0,
    kind: str = "code",
) -> dict[str, object]:
    """Compute complexity score, 4-level badge (C/B/A/S), and domain-merged pipeline."""
    if not (1 <= scope <= 3):
        raise ValueError("scope must be between 1 and 3")
    if not (0 <= risk <= 3):
        raise ValueError("risk must be between 0 and 3")
    if not (0 <= novelty <= 3):
        raise ValueError("novelty must be between 0 and 3")
    if not (0 <= ambiguity <= 2):
        raise ValueError("ambiguity must be between 0 and 2")
    if coupling not in (0, 1, 2):
        raise ValueError("coupling must be 0, 1, or 2")
    if not math.isfinite(multiplier) or multiplier <= 0:
        raise ValueError("multiplier must be a finite number > 0")

    kinds = _parse_kinds(kind)
    scope_factor = 1.0 + 0.2 * coupling * (scope - 0.5)
    density = risk + 0.8 * novelty + 0.6 * ambiguity
    raw = round(0.5 * scope + density * scope_factor, 2)
    score = round(raw * multiplier, 2)
    if not math.isfinite(score):
        raise ValueError("score overflowed finite float range")

    guardrail_applied: str | None = None
    if risk >= 3 and score <= 4.50:
        score = 4.51
        guardrail_applied = "risk_floor_complex"
    elif ambiguity >= 2 and score <= 2.20:
        score = 2.21
        guardrail_applied = "ambiguity_floor_standard"

    rank, profile_key, label = HIGH_STAKES_BAND
    for ceiling, cand_rank, cand_profile, cand_label in PROFILE_BANDS:
        if score <= ceiling:
            rank, profile_key, label = cand_rank, cand_profile, cand_label
            break

    preps = [PLAYBOOKS[k][profile_key].prep for k in kinds]
    if profile_key != "micro":
        preps.insert(0, "Agree brief plan before implementation unless approved or waived")
    toolings = [PLAYBOOKS[k][profile_key].tooling for k in kinds]
    gate_list: list[str] = []
    for k in kinds:
        gate_list.extend(PLAYBOOKS[k][profile_key].gates)

    if novelty >= 2 and profile_key in ("micro", "standard"):
        toolings.append("Phase Tooling Check required (Novelty >= 2)")
    if ambiguity == 1 and "code" in kinds and profile_key != "micro":
        gate_list.append("User-Simulator (if UX/CLI changes)")
    elif ambiguity >= 2:
        if "code" in kinds or "docs" in kinds:
            gate_list.append("User-Simulator / Two-Pass")

    optional_reviews: list[str] = []
    if rank == "B" and ambiguity:
        optional_reviews.append("Focused review of ambiguous behavior")
    if rank in ("A", "S"):
        optional_reviews.append("Tier 2 code-review" if "code" in kinds else "Domain review")
        if rank == "S" or ambiguity >= 2:
            optional_reviews.append("Adversarial Red-Team + Judge")

    if "infra" in kinds or risk >= 2:
        execution_mode = "sequential_isolated (high risk/coupling; avoid blind parallelism)" if coupling >= 1 else "sequential_verified"
    elif scope >= 2 and coupling == 0:
        execution_mode = "solo (independent slices; delegate only if justified)"
    elif coupling == 2 and kinds != ["research"]:
        execution_mode = "sequential_isolated (high coupling / shared state)"
    else:
        execution_mode = "solo by default"

    kind_tag = ",".join(kinds)
    return {
        "score": score,
        "raw": raw,
        "multiplier": multiplier,
        "kind": kind_tag,
        "rank": rank,
        "badge": f"[{rank} | {kind_tag}]",
        "profile": profile_key,
        "label": label,
        "preflight": _dedup_join(preps),
        "tooling_check": _dedup_join(toolings),
        "gates": _dedup_join(gate_list),
        "optional_reviews": optional_reviews,
        "review_policy": "explicit_request_only",
        "checklist": CHECKLIST_MODES[profile_key],
        "execution_mode": execution_mode,
        "guardrail_applied": guardrail_applied,
    }


def _bounded_int(low: int, high: int) -> Callable[[str], int]:
    def _parse(value: str) -> int:
        try:
            parsed = int(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(f"must be an integer between {low} and {high}") from exc
        if parsed < low or parsed > high:
            raise argparse.ArgumentTypeError(f"must be between {low} and {high}")
        return parsed

    return _parse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Calculate Locus task profile (C/B/A/S) and domain pipeline.")
    parser.add_argument("--scope", type=_bounded_int(1, 3), required=True, help="1 (1-2 files) | 2 (3-10 files) | 3 (10+ / cross-repo)")
    parser.add_argument("--risk", type=_bounded_int(0, 3), required=True, help="0 (read-only/docs) | 1 (UI/CLI/local) | 2 (API/state) | 3 (DB/auth/prod)")
    parser.add_argument("--novelty", type=_bounded_int(0, 3), required=True, help="0 (known) | 1 (search) | 2 (new stack/arch) | 3 (unfamiliar)")
    parser.add_argument("--ambiguity", type=_bounded_int(0, 2), default=0, help="0 (auto-tested) | 1 (UX/manual check) | 2 (subjective / no deterministic tests)")
    parser.add_argument("--coupling", type=_bounded_int(0, 2), default=1, help="0 (splittable) | 1 (standard) | 2 (tightly coupled)")
    parser.add_argument("--kind", default="code", help="Comma-separated: code, research, infra, docs")
    parser.add_argument("--context", choices=sorted(CONTEXT_MULTIPLIERS), default="personal", help="personal | oss | work")
    parser.add_argument("--multiplier", type=float, default=None, help="Override context multiplier")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)

    multiplier = args.multiplier if args.multiplier is not None else CONTEXT_MULTIPLIERS[args.context]
    if not math.isfinite(multiplier) or multiplier <= 0:
        parser.error("--multiplier must be a finite number > 0")

    try:
        result = grade_task(args.scope, args.risk, args.novelty, args.ambiguity, args.coupling, multiplier, args.kind)
    except ValueError as exc:
        parser.error(str(exc))

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0

    print(f"Badge: {result['badge']} ({result['label']}, Score: {result['score']})")
    if result["guardrail_applied"]:
        print(f"Guardrail: {result['guardrail_applied']}")
    print(f"Execution: {result['execution_mode']}")
    print(f"Prep: {result['preflight']}")
    print(f"Tooling: {result['tooling_check']}")
    print(f"Suggested checks: {result['gates']}")
    print(f"Suggested checklist: {result['checklist']}")
    if result["optional_reviews"]:
        print("Optional reviews (explicit request only): " + ", ".join(result["optional_reviews"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

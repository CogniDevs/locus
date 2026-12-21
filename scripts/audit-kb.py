"""Audit Locus knowledge base integrity, instruction shims, markdown links, and wiki lint health.

Inspired by gortex's audit_agent_config, Karpathy's LLM Wiki Lint, and A-MEM/SleepGate hygiene:
1. Validates knowledge/index.json: valid JSON, allowed knowledge/{cards,gotchas,patterns}/
   prefixes, unique id/file, existing files on disk, valid related/superseded_by refs, and zero orphan .md cards.
2. Validates thin instruction shims (CLAUDE.md, GEMINI.md, .cursorrules).
3. Validates relative markdown links (`./...`, `../...`) in AGENTS.md, README.md,
   docs, skills, evals (except local reports), memory, examples, inbox/archive READMEs, hubs, and knowledge.
4. Optional --lint / --strict checks: AGENTS.md line budget (<= 200), docs/INDEX.md parity,
   stale inbox notes (> 14 days), and superseded entries missing superseded_by.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import time
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from hook_common import SECRET_PATTERNS

import palaces

REPO_ROOT = _SCRIPTS_DIR.parent
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")

KNOWLEDGE_SUBDIRS = ("cards", "gotchas", "patterns")
ALLOWED_KNOWLEDGE_PREFIXES = tuple(f"knowledge/{sub}/" for sub in KNOWLEDGE_SUBDIRS)
ALLOWED_STATUSES = {"active", "superseded", "stale", "deprecated", "archived"}
ALLOWED_LEVELS = {"MUST", "SHOULD", "MAY"}
SHIM_MAX_NONEMPTY_LINES = 8
AGENTS_MAX_NONEMPTY_LINES = 200
SKILL_MAX_NONEMPTY_LINES = 250
SKILL_DESC_MAX_CHARS = 250
CARD_MAX_NONEMPTY_LINES = 220
INBOX_STALE_DAYS = 14
SHIM_SPECS: tuple[tuple[str, bool], ...] = (
    ("CLAUDE.md", True),
    ("GEMINI.md", True),
    (".cursorrules", False),
)


def audit_index(repo_root: Path) -> tuple[int, list[str], list[str]]:
    """Validate knowledge/index.json entries, boundaries, uniqueness, graph links, and orphan cards."""
    index_path = repo_root / "knowledge" / "index.json"
    if not index_path.is_file():
        return 0, [f"missing index file: {index_path}"], []

    try:
        data = json.loads(index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return 0, [f"invalid JSON in knowledge/index.json: {exc}"], []

    if not isinstance(data, list):
        return 0, ["knowledge/index.json must contain a JSON array"], []

    errors: list[str] = []
    warnings: list[str] = []
    seen_ids: set[str] = set()
    seen_files: set[str] = set()

    for idx, entry in enumerate(data):
        if not isinstance(entry, dict):
            errors.append(f"knowledge/index.json[{idx}]: expected object, got {type(entry).__name__}")
            continue

        entry_id = entry.get("id")
        if not entry_id or not isinstance(entry_id, str):
            errors.append(f"knowledge/index.json[{idx}]: missing or invalid 'id' field")
            entry_label = f"index[{idx}]"
        else:
            entry_label = entry_id
            if entry_id in seen_ids:
                errors.append(f"knowledge/index.json ({entry_id}): duplicate 'id'")
            seen_ids.add(entry_id)

        rel_file = entry.get("file")
        if not rel_file or not isinstance(rel_file, str):
            errors.append(f"knowledge/index.json ({entry_label}): missing or invalid 'file' field")
            continue

        norm_file = rel_file.replace("\\", "/")
        if not norm_file.startswith(ALLOWED_KNOWLEDGE_PREFIXES):
            errors.append(
                f"knowledge/index.json ({entry_label}): 'file' must start with one of "
                f"{ALLOWED_KNOWLEDGE_PREFIXES}, got '{rel_file}'"
            )

        if not norm_file.endswith(".md") or any(part in ("", ".", "..") for part in norm_file.split("/")):
            errors.append(
                f"knowledge/index.json ({entry_label}): 'file' must be a canonical Markdown path, got '{rel_file}'"
            )

        if norm_file in seen_files:
            errors.append(f"knowledge/index.json ({entry_label}): duplicate 'file' '{norm_file}'")
        seen_files.add(norm_file)

        knowledge_root = (repo_root / "knowledge").resolve()
        target = (repo_root / norm_file).resolve()
        if not target.is_relative_to(knowledge_root):
            errors.append(f"knowledge/index.json ({entry_label}): 'file' escapes knowledge/ directory: '{rel_file}'")
        elif not target.is_file():
            errors.append(f"knowledge/index.json ({entry_label}): missing file '{rel_file}'")

        status = entry.get("status")
        pinned = entry.get("pinned")
        if "pinned" in entry and not isinstance(pinned, bool):
            errors.append(f"knowledge/index.json ({entry_label}): 'pinned' must be a boolean")

        title = entry.get("title")
        if "title" in entry and (not isinstance(title, str) or not title.strip()):
            errors.append(f"knowledge/index.json ({entry_label}): 'title' must be a non-empty string")

        level = entry.get("level")
        if "level" in entry and (not isinstance(level, str) or level not in ALLOWED_LEVELS):
            errors.append(
                f"knowledge/index.json ({entry_label}): invalid 'level' '{level}' (expected one of {sorted(ALLOWED_LEVELS)})"
            )

        if "type" in entry or "contexts" in entry:
            expected = {"cards": ("concept", "reference"), "gotchas": ("gotcha",),
                        "patterns": ("pattern",)}.get(norm_file.split("/")[1], ())
            if entry.get("type") not in expected:
                errors.append(f"{entry_label}: type does not match card folder")
            ctx = entry.get("contexts")
            subject = entry.get("domain")
            if not isinstance(ctx, list) or not all(isinstance(v, str) and re.fullmatch(
                    r"[a-z0-9]+(?:-[a-z0-9]+)*", v) for v in [subject, *ctx]):
                errors.append(f"{entry_label}: invalid domain or contexts")
            elif subject in ctx or len(ctx) != len(set(ctx)):
                errors.append(f"{entry_label}: repeated context or subject")

        for list_field in ("tags", "stack", "recall_when"):
            if list_field in entry:
                val = entry.get(list_field)
                if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                    errors.append(f"knowledge/index.json ({entry_label}): '{list_field}' must be a list of strings")

        if status is not None:
            if not isinstance(status, str) or status.lower() not in ALLOWED_STATUSES:
                errors.append(
                    f"knowledge/index.json ({entry_label}): invalid 'status' '{status}' "
                    f"(expected one of {sorted(ALLOWED_STATUSES)})"
                )
            elif status.lower() == "superseded" and not entry.get("superseded_by"):
                warnings.append(f"knowledge/index.json ({entry_label}): status is 'superseded' without 'superseded_by'")
            elif status.lower() == "stale":
                if pinned:
                    warnings.append(f"knowledge/index.json ({entry_label}): pinned card is marked 'stale'")
                else:
                    warnings.append(f"knowledge/index.json ({entry_label}): card is 'stale' (candidate for refresh or archive)")

    # Second pass: validate optional graph references (related, superseded_by) against all known IDs.
    superseded_map: dict[str, str] = {}
    for entry in data:
        if not isinstance(entry, dict):
            continue
        entry_label = str(entry.get("id", "<unknown>"))
        superseded_by = entry.get("superseded_by")
        if superseded_by is not None:
            if not isinstance(superseded_by, str) or superseded_by not in seen_ids:
                errors.append(
                    f"knowledge/index.json ({entry_label}): 'superseded_by' references unknown id '{superseded_by}'"
                )
            elif superseded_by == entry_label:
                errors.append(f"knowledge/index.json ({entry_label}): 'superseded_by' cannot reference itself")
            else:
                superseded_map[entry_label] = superseded_by
        related = entry.get("related")
        if related is not None:
            if not isinstance(related, list) or not all(isinstance(r, str) for r in related):
                errors.append(f"knowledge/index.json ({entry_label}): 'related' must be a list of string ids")
            else:
                for rel_id in related:
                    if rel_id not in seen_ids:
                        errors.append(
                            f"knowledge/index.json ({entry_label}): 'related' references unknown id '{rel_id}'"
                        )
                    elif rel_id == entry_label:
                        errors.append(f"knowledge/index.json ({entry_label}): 'related' cannot reference itself")

    for start_id in superseded_map:
        cur = start_id
        visited: set[str] = set()
        while cur in superseded_map:
            if cur in visited:
                errors.append(f"knowledge/index.json ({start_id}): cycle detected in 'superseded_by' chain")
                break
            visited.add(cur)
            cur = superseded_map[cur]

    knowledge_dir = repo_root / "knowledge"
    for sub in KNOWLEDGE_SUBDIRS:
        sub_dir = knowledge_dir / sub
        if not sub_dir.is_dir():
            continue
        for md_path in sorted(sub_dir.rglob("*.md")):
            rel_posix = md_path.relative_to(repo_root).as_posix()
            if rel_posix not in seen_files:
                errors.append(f"knowledge orphan file not in index.json: '{rel_posix}'")

    return len(data), errors, warnings


def audit_instruction_shims(repo_root: Path) -> tuple[int, list[str]]:
    """Validate thin instruction shims point to AGENTS.md and stay within line budget."""
    errors: list[str] = []
    source = repo_root / "AGENTS.md"
    if not source.is_file() or not source.read_text(encoding="utf-8-sig").strip():
        errors.append("AGENTS.md: missing or empty instruction source")

    for filename, requires_at_mention in SHIM_SPECS:
        shim_path = repo_root / filename
        if not shim_path.is_file():
            errors.append(f"missing instruction shim: '{filename}'")
            continue

        content = shim_path.read_text(encoding="utf-8")
        non_empty = [line for line in content.splitlines() if line.strip()]
        if len(non_empty) > SHIM_MAX_NONEMPTY_LINES:
            errors.append(
                f"{filename}: {len(non_empty)} non-empty lines exceeds limit of {SHIM_MAX_NONEMPTY_LINES}"
            )
        # Ignore example imports and comments, and match the complete target.
        active = re.sub(r"<!--.*?(?:-->|\Z)|~~~.*?(?:~~~|\Z)", "", content, flags=re.DOTALL)
        if requires_at_mention:
            if not re.search(r"(?<!\S)@(?:\./)?AGENTS\.md(?=\s|$)", _strip_fences(active)):
                errors.append(f"{filename}: must include an active '@AGENTS.md' import")
        elif not re.search(r"\bAGENTS\.md\b(?![./\\-]\w)", active):
            errors.append(f"{filename}: must reference 'AGENTS.md'")

    return len(SHIM_SPECS), errors


def _strip_fences(text: str) -> str:
    return INLINE_CODE_RE.sub("", FENCE_RE.sub("", text))


def audit_markdown_links(repo_root: Path) -> tuple[int, int, list[str]]:
    """Validate relative links in shared Markdown, excluding local evaluation reports."""
    targets: list[Path] = []
    for rel_doc in ("AGENTS.md", "README.md", "README.ru.md", "docs/INDEX.md", "inbox/README.md", "archive/README.md"):
        doc_path = repo_root / rel_doc
        if doc_path.is_file():
            targets.append(doc_path)

    hubs_dir = repo_root / "hubs"
    if hubs_dir.is_dir():
        targets.extend(sorted(hubs_dir.glob("*.md")))

    knowledge_dir = repo_root / "knowledge"
    for sub in KNOWLEDGE_SUBDIRS:
        sub_dir = knowledge_dir / sub
        if sub_dir.is_dir():
            targets.extend(sorted(sub_dir.rglob("*.md")))

    for extra_dir_name in ("skills", "memory", "docs", "examples", "palaces"):
        extra_dir = repo_root / extra_dir_name
        if extra_dir.is_dir():
            targets.extend(sorted(extra_dir.rglob("*.md")))

    evals_dir = repo_root / "evals"
    if evals_dir.is_dir():
        reports = evals_dir / "reports"
        targets.extend(path for path in sorted(evals_dir.rglob("*.md")) if reports not in path.parents)

    journal_readme = repo_root / "journal" / "README.md"
    if journal_readme.is_file():
        targets.append(journal_readme)

    targets = list(dict.fromkeys(targets))

    checked_links = 0
    errors: list[str] = []

    for md_path in targets:
        content = _strip_fences(md_path.read_text(encoding="utf-8"))
        for match in LINK_RE.finditer(content):
            raw_target = match.group(1).strip()
            if not raw_target or raw_target.startswith(("http://", "https://", "mailto:", "#", "data:", "/", "file://")):
                continue

            clean_target = raw_target.split("#", 1)[0].split("?", 1)[0]
            if not clean_target:
                continue

            checked_links += 1
            resolved = (md_path.parent / clean_target).resolve()
            rooms = repo_root / "palaces"
            if md_path.is_relative_to(rooms):
                owner = rooms / md_path.relative_to(rooms).parts[0]
                if not any(resolved.is_relative_to(folder) for folder in
                           (owner, repo_root / "skills", repo_root / "knowledge")):
                    errors.append(f"{md_path.relative_to(repo_root)}: forbidden palace link")
            elif resolved.is_relative_to(rooms) and md_path.relative_to(repo_root).parts[0] in ("skills", "knowledge"):
                errors.append("core knowledge and skills cannot link to a palace")
            if not resolved.exists():
                rel_md = md_path.relative_to(repo_root).as_posix()
                errors.append(f"{rel_md}: broken link '{raw_target}'")

    return len(targets), checked_links, errors


def audit_secrets(repo_root: Path) -> list[str]:
    """Scan KB text files for accidental secret or private key leaks."""
    errors: list[str] = []
    candidates: list[Path] = []
    for root_file in ("AGENTS.md", "README.md", "README.ru.md", "CLAUDE.md", "GEMINI.md", ".cursorrules"):
        p = repo_root / root_file
        if p.is_file():
            candidates.append(p)
    scripts_dir = repo_root / "scripts"
    if scripts_dir.is_dir():
        for py_path in sorted(scripts_dir.glob("*.py")):
            if py_path.name != "audit-kb.py":
                candidates.append(py_path)
    for root_name in ("knowledge", "journal", "memory", "skills", "docs", "inbox", "hubs", "archive", "examples", "palaces"):
        root_dir = repo_root / root_name
        if not root_dir.is_dir():
            continue
        allowed_suffixes = (".md", ".json", ".py", ".sh", ".jsonl", ".txt", ".csv") if root_name in ("skills", "palaces") else (".md", ".json")
        for path in sorted(root_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in allowed_suffixes:
                candidates.append(path)

    for path in candidates:
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(repo_root).as_posix()
        for label, pat in SECRET_PATTERNS:
            for match in pat.finditer(text):
                snippet = match.group(0)
                if any(marker in snippet.lower() for marker in ("example", "xxxx", "placeholder")):
                    continue
                errors.append(f"{rel}: potential secret leak detected ({label})")
                break
    return errors


def _lint_skill_frontmatter(skill_md: Path, rel: str, text: str) -> list[str]:
    """Validate that SKILL.md has YAML frontmatter with 'name' and single-line 'description' <= 250 chars."""
    warnings: list[str] = []
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        warnings.append(f"{rel}: missing YAML frontmatter (expected '---' block with name and description)")
        return warnings
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        warnings.append(f"{rel}: unterminated YAML frontmatter (missing closing '---')")
        return warnings

    fm_lines = lines[1:end_idx]
    name_val: str | None = None
    desc_idx: int | None = None
    desc_rest = ""
    for idx, line in enumerate(fm_lines):
        if name_val is None:
            nm = re.match(r"^name:\s*(.*)$", line)
            if nm:
                name_val = nm.group(1).strip().strip("'\"")
        if desc_idx is None:
            dm = re.match(r"^description:\s*(.*)$", line)
            if dm:
                desc_idx = idx
                desc_rest = dm.group(1).strip()

    if not name_val:
        warnings.append(f"{rel}: missing or empty 'name' in SKILL.md frontmatter")

    if desc_idx is None:
        warnings.append(f"{rel}: missing 'description' in SKILL.md frontmatter")
    else:
        has_indented_next = desc_idx + 1 < len(fm_lines) and fm_lines[desc_idx + 1].startswith((" ", "\t"))
        if desc_rest in (">", ">-", ">+", "|", "|-", "|+") or (desc_rest and has_indented_next):
            warnings.append(f"{rel}: 'description' in SKILL.md frontmatter must be single-line")
        elif not desc_rest and has_indented_next:
            warnings.append(f"{rel}: 'description' in SKILL.md frontmatter must be single-line")
        else:
            desc_clean = desc_rest.strip("'\"")
            if not desc_clean:
                warnings.append(f"{rel}: empty 'description' in SKILL.md frontmatter")
            elif len(desc_clean) > SKILL_DESC_MAX_CHARS:
                warnings.append(
                    f"{rel}: SKILL.md description too long ({len(desc_clean)} chars > {SKILL_DESC_MAX_CHARS})"
                )
    return warnings


def lint_wiki_health(repo_root: Path) -> list[str]:
    """Run non-destructive wiki hygiene checks (Karpathy Lint / SleepGate / Hermes skill_linter)."""
    warnings: list[str] = []

    agents_path = repo_root / "AGENTS.md"
    if agents_path.is_file():
        non_empty = [l for l in agents_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        if len(non_empty) > AGENTS_MAX_NONEMPTY_LINES:
            warnings.append(
                f"AGENTS.md has {len(non_empty)} non-empty lines (recommended <= {AGENTS_MAX_NONEMPTY_LINES} for attention budget)"
            )

    for skills_dir in (repo_root / "skills", repo_root / "palaces"):
        for skill_md in sorted(skills_dir.rglob("SKILL.md")):
            text = skill_md.read_text(encoding="utf-8", errors="replace")
            rel = skill_md.relative_to(repo_root).as_posix()
            non_empty = [l for l in text.splitlines() if l.strip()]
            if len(non_empty) > SKILL_MAX_NONEMPTY_LINES:
                warnings.append(
                    f"{rel}: oversized SKILL.md ({len(non_empty)} non-empty lines > {SKILL_MAX_NONEMPTY_LINES}; split into references/)"
                )
            warnings.extend(_lint_skill_frontmatter(skill_md, rel, text))

    knowledge_dir = repo_root / "knowledge"
    for sub in KNOWLEDGE_SUBDIRS:
        sub_dir = knowledge_dir / sub
        if not sub_dir.is_dir():
            continue
        for card_md in sorted(sub_dir.rglob("*.md")):
            non_empty = [l for l in card_md.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
            if len(non_empty) > CARD_MAX_NONEMPTY_LINES:
                rel = card_md.relative_to(repo_root).as_posix()
                warnings.append(
                    f"{rel}: oversized atomic card ({len(non_empty)} non-empty lines > {CARD_MAX_NONEMPTY_LINES}; move long-form guide to docs/)"
                )

    docs_dir = repo_root / "docs"
    docs_index = docs_dir / "INDEX.md"
    if docs_dir.is_dir() and docs_index.is_file():
        pending = [docs_index.resolve()]
        indexed_paths = set(pending)
        while pending:
            current = pending.pop()
            for match in LINK_RE.finditer(_strip_fences(current.read_text(encoding="utf-8"))):
                target = match.group(1).strip().split("#", 1)[0].split("?", 1)[0]
                if not target or ":" in target or target.startswith(("/", "\\")):
                    continue
                child = (current.parent / target).resolve()
                if not child.is_relative_to(docs_dir.resolve()) or child in indexed_paths:
                    continue
                indexed_paths.add(child)
                if child.name == "INDEX.md" and child.is_file():
                    pending.append(child)

        for doc_md in sorted(docs_dir.rglob("*.md")):
            if doc_md.resolve() not in indexed_paths:
                rel_doc = doc_md.relative_to(repo_root).as_posix()
                warnings.append(f"docs orphan file not listed in docs/INDEX.md: '{rel_doc}'")

    inbox_dir = repo_root / "inbox"
    if inbox_dir.is_dir():
        today = datetime.date.today()
        now = time.time()
        stale_cutoff = INBOX_STALE_DAYS * 86400
        for md_file in sorted(inbox_dir.glob("*.md")):
            if md_file.name.upper() == "README.MD" or "-session-" in md_file.name:
                continue
            m_date = re.match(r"^(\d{4}-\d{2}-\d{2})\b", md_file.stem)
            if m_date:
                try:
                    days = (today - datetime.date.fromisoformat(m_date.group(1))).days
                    if days > INBOX_STALE_DAYS:
                        warnings.append(f"stale inbox note ({days}d old): 'inbox/{md_file.name}' -> distill or archive")
                    continue
                except ValueError:
                    pass
            age = now - md_file.stat().st_mtime
            if age > stale_cutoff:
                days = int(age // 86400)
                warnings.append(f"stale inbox note ({days}d old): 'inbox/{md_file.name}' -> distill or archive")

    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Locus knowledge base integrity and wiki lint health.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Path to Locus root directory (default: repo root)")
    parser.add_argument("--lint", action="store_true", help="Print wiki hygiene warnings (AGENTS size, docs parity, stale inbox)")
    parser.add_argument("--strict", action="store_true", help="Treat lint warnings as failures (exit code 1)")
    args = parser.parse_args()
    repo_root = args.root.resolve()

    index_count, index_errors, index_warnings = audit_index(repo_root)
    shim_count, shim_errors = audit_instruction_shims(repo_root)
    try:
        palace_errors = palaces.audit_tree(repo_root)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"FAIL: palace tree: {exc}")
        return 1
    md_files, link_count, link_errors = audit_markdown_links(repo_root)
    secret_errors = audit_secrets(repo_root)
    lint_warnings = index_warnings + lint_wiki_health(repo_root)

    all_errors = palace_errors + index_errors + shim_errors + link_errors + secret_errors

    print(
        f"KB Audit: {index_count} index entries, {shim_count} instruction shims, "
        f"{md_files} markdown files ({link_count} relative links) checked."
    )
    if all_errors:
        print(f"FAIL: {len(all_errors)} issue(s) found:")
        for err in all_errors:
            print(f"  - {err}")
        if lint_warnings and (args.lint or args.strict):
            print(f"LINT WARNINGS ({len(lint_warnings)}):")
            for warn in lint_warnings:
                print(f"  - {warn}")
        return 1

    if lint_warnings:
        if args.lint or args.strict:
            print(f"LINT WARNINGS ({len(lint_warnings)}):")
            for warn in lint_warnings:
                print(f"  - {warn}")
        else:
            print(f"Lint note: {len(lint_warnings)} warning(s) (run with --lint to inspect).")
        if args.strict:
            return 1

    print("PASS: index boundaries, shims, markdown links, and secret scan are valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

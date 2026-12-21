#!/usr/bin/env python3
"""Compact, deterministic BM25 search across Locus knowledge, docs, skills, inbox, and journal."""

from __future__ import annotations

import argparse
import datetime
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parent.parent
ALL_SCOPES = ("knowledge", "docs", "skills", "inbox", "journal")
TOKEN_RE = re.compile(r"[a-z0-9а-яё][a-z0-9а-яё._/-]*[a-z0-9а-яё]|[a-z0-9а-яё]", re.IGNORECASE)


@dataclass
class SearchDoc:
    scope: str
    title_tokens: list[str]
    body_tokens: list[str]
    render_text: str
    compact_text: str = ""
    recency_key: str = ""
    multiplier: float = 1.0
    domain: str = ""
    status: str = "active"
    raw: dict | None = None


def _tokenize(text: str) -> list[str]:
    """Extract normalized tokens plus sub-tokens split on separators (-, _, ., /)."""
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(text.lower()):
        clean = raw.strip("._/-")
        if not clean:
            continue
        tokens.append(clean)
        if any(sep in clean for sep in ("-", "_", ".", "/")):
            for part in re.split(r"[-_./]+", clean):
                if len(part) >= 2:
                    tokens.append(part)
    return tokens


def _query_terms(query: str) -> list[str]:
    return list(dict.fromkeys(_tokenize(query)))


def _fuzzy_token_match(term: str, tok: str) -> bool:
    if len(term) < 4 or len(tok) < 4:
        return False
    if tok.startswith(term) or term.startswith(tok):
        return True
    if (term.endswith("ies") and tok == term[:-3] + "y") or (tok.endswith("ies") and term == tok[:-3] + "y"):
        return True
    if len(term) >= 5 and len(tok) >= 5 and abs(len(term) - len(tok)) <= 3:
        prefix_len = max(5, min(len(term), len(tok)) - 2)
        return term[:prefix_len] == tok[:prefix_len]
    return False


def _bm25_rank(docs: list[SearchDoc], terms: list[str], k1: float = 1.5, b: float = 0.75) -> list[tuple[float, SearchDoc]]:
    """Rank documents using Okapi BM25 with weighted title/metadata fields and prefix fallback."""
    if not docs or not terms:
        return []

    doc_tokens: list[list[str]] = []
    for d in docs:
        # Weight metadata/title tokens 3x for higher precision on IDs, tags, and headings.
        combined = (d.title_tokens * 3) + d.body_tokens
        doc_tokens.append(combined)

    n_docs = len(docs)
    avgdl = sum(len(t) for t in doc_tokens) / max(n_docs, 1)
    if avgdl <= 0:
        avgdl = 1.0

    df: Counter[str] = Counter()
    tfs: list[Counter[str]] = []

    for toks in doc_tokens:
        tf = Counter(toks)
        tfs.append(tf)
        for term in set(terms):
            if tf[term] > 0:
                df[term] += 1
            elif len(term) >= 4 and any(_fuzzy_token_match(term, tok) for tok in tf):
                df[term] += 1

    ranked: list[tuple[float, SearchDoc]] = []
    for doc, toks, tf in zip(docs, doc_tokens, tfs):
        dl = len(toks)
        score = 0.0
        for term in terms:
            freq = float(tf[term])
            if freq == 0.0 and len(term) >= 4:
                # Lightweight stem-prefix fallback for Russian/English inflections.
                prefix_hits = sum(
                    cnt for tok, cnt in tf.items() if _fuzzy_token_match(term, tok)
                )
                freq = min(0.8, 0.4 * prefix_hits)
            if freq <= 0.0:
                continue

            term_df = df[term]
            idf = math.log(1.0 + (n_docs - term_df + 0.5) / (term_df + 0.5))
            denom = freq + k1 * (1.0 - b + b * (dl / avgdl))
            score += idf * ((freq * (k1 + 1.0)) / max(denom, 1e-9))

        if score > 0.0:
            ranked.append((score * doc.multiplier, doc))

    ranked.sort(key=lambda item: (round(item[0], 6), item[1].recency_key), reverse=True)
    return ranked


def _read_head(path: Path, max_lines: int = 120) -> str:
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            return "".join(stream.readline() for _ in range(max_lines)).rstrip("\n")
    except OSError:
        return ""


def collect_knowledge(domain_filter: str = "", active_only: bool = False, repo_root: Path = REPO_ROOT,
                      card_type: str = "", context: str = "") -> list[SearchDoc]:
    index_path = repo_root / "knowledge" / "index.json"
    if not index_path.is_file():
        return []
    entries = json.loads(index_path.read_text(encoding="utf-8"))
    docs: list[SearchDoc] = []
    for entry in entries:
        domain = str(entry.get("domain", ""))
        if domain_filter and domain_filter.lower() not in (domain.lower(), entry.get("legacy_domain"), *entry.get("contexts", [])):
            continue
        if card_type and entry.get("type") != card_type:
            continue
        if context and context not in entry.get("contexts", []):
            continue
        status = str(entry.get("status", "active")).lower()
        if active_only and status in ("superseded", "deprecated", "archived", "stale"):
            continue

        rel_file = str(entry.get("file", ""))
        file_path = repo_root / rel_file
        body_text = _read_head(file_path, max_lines=220) if file_path.is_file() else ""

        meta_text = " ".join(
            [
                str(entry.get("id", "")),
                str(entry.get("title", "")),
                domain, " ".join(entry.get("contexts", [])), entry.get("type", ""),
                " ".join(entry.get("stack", [])),
                " ".join(entry.get("tags", [])),
                " ".join(entry.get("recall_when", [])),
                rel_file,
            ]
        )

        superseded_by = entry.get("superseded_by")
        pinned = bool(entry.get("pinned", False))
        stale_badge = ""
        multiplier = 1.15 if pinned else 1.0
        if status in ("superseded", "deprecated"):
            multiplier = 0.35
            stale_badge = f" [STALE -> {superseded_by}]" if superseded_by else " [STALE]"
        elif status == "archived":
            multiplier = 0.35
            stale_badge = " [ARCHIVED]"
        elif status == "stale":
            multiplier = 0.5
            stale_badge = " [STALE]"

        tags_preview = ", ".join(entry.get("tags", [])[:5])
        rendered = (
            f"- [{entry.get('level', 'NOTE')}]{stale_badge} {entry.get('title')} "
            f"-> {rel_file} (tags: {tags_preview})"
        )
        compact = f"- [{entry.get('id') or entry.get('level', 'NOTE')}]{stale_badge} {entry.get('title')} -> {rel_file}"
        docs.append(
            SearchDoc(
                scope="knowledge",
                title_tokens=_tokenize(meta_text),
                body_tokens=_tokenize(body_text),
                render_text=rendered,
                compact_text=compact,
                multiplier=multiplier,
                domain=domain,
                status=status,
                raw={
                    "id": entry.get("id"),
                    "title": entry.get("title"),
                    "file": rel_file,
                    "level": entry.get("level"),
                    "domain": domain,
                    "type": entry.get("type"), "contexts": entry.get("contexts", []),
                    "status": status,
                    "superseded_by": superseded_by,
                    "related": entry.get("related", []),
                },
            )
        )
    return docs


def collect_docs(repo_root: Path = REPO_ROOT) -> list[SearchDoc]:
    index_path = repo_root / "docs" / "INDEX.md"
    if not index_path.is_file():
        return []
    docs: list[SearchDoc] = []
    for line in index_path.read_text(encoding="utf-8").splitlines():
        stripped = line.lstrip()
        if not stripped.startswith(("|", "- ", "* ")) or "](" not in stripped:
            continue
        clean = line.strip()
        match = re.search(r"\[([^\]]+)\]\(([^)]+)\)", clean)
        title = match.group(1) if match else clean
        rel_link = match.group(2) if match else ""
        doc_path = (index_path.parent / rel_link).resolve() if rel_link else None
        body_text = _read_head(doc_path, max_lines=200) if doc_path and doc_path.is_file() else ""
        compact_target = f"docs/{rel_link.removeprefix('./')}" if rel_link else "docs/INDEX.md"
        docs.append(
            SearchDoc(
                scope="docs",
                title_tokens=_tokenize(clean),
                body_tokens=_tokenize(body_text),
                render_text=f"- {clean}",
                compact_text=f"- [{title}] -> {compact_target}",
                raw={"line": clean, "link": rel_link},
            )
        )
    return docs


def _extract_frontmatter_description(head: str) -> str:
    """Extract single-line or multiline YAML frontmatter description as a collapsed single-line string."""
    lines = head.splitlines()
    if lines and lines[0].strip() == "---":
        end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), len(lines))
        fm_lines = lines[1:end_idx]
    else:
        fm_lines = lines

    for idx, line in enumerate(fm_lines):
        m = re.match(r"^description:\s*(.*)$", line)
        if not m:
            continue
        rest = m.group(1).strip()
        is_block = rest in (">", ">-", ">+", "|", "|-", "|+") or rest == ""
        parts: list[str] = [] if is_block else [rest]
        j = idx + 1
        while j < len(fm_lines):
            nxt = fm_lines[j]
            if nxt.startswith((" ", "\t")):
                stripped = nxt.strip()
                if stripped:
                    parts.append(stripped)
                j += 1
            elif not nxt.strip():
                k = j + 1
                while k < len(fm_lines) and not fm_lines[k].strip():
                    k += 1
                if k < len(fm_lines) and fm_lines[k].startswith((" ", "\t")):
                    j += 1
                else:
                    break
            else:
                break
        return " ".join(parts).strip().strip("'\"")
    return ""


def collect_skills(repo_root: Path = REPO_ROOT, local=()) -> list[SearchDoc]:
    skills_dir = repo_root / "skills"
    docs: list[SearchDoc] = []
    for skill_file in [*sorted(skills_dir.rglob("SKILL.md")), *local]:
        head = _read_head(skill_file, max_lines=250)
        rel = skill_file.relative_to(repo_root).as_posix()
        name_match = re.search(r"^name:\s*(.+)$", head, re.MULTILINE)
        name = (name_match.group(1).strip().strip("'\"") if name_match else skill_file.parent.name)
        desc = _extract_frontmatter_description(head)[:120]
        rendered = f"- `{name}` -> {rel}" + (f" ({desc})" if desc else "")
        docs.append(
            SearchDoc(
                scope="skills",
                title_tokens=_tokenize(f"{name} {rel} {desc}"),
                body_tokens=_tokenize(head),
                render_text=rendered,
                compact_text=f"- `{name}` -> {rel}",
                raw={"name": name, "file": rel, "description": desc},
            )
        )
    return docs


def plan_fields(head: str) -> dict:
    """Only explicit, open proposals are eligible for proactive recall."""
    fields = {}
    for line in head.splitlines()[:12]:
        key, sep, value = line.partition(":")
        if sep and key.lower() in {"plan", "topics", "status"}:
            fields[key.lower()] = value.strip()
    if not fields.get("plan") or fields.get("status", "open").lower() not in {"open", "pending"}:
        return {}
    return {"plan": fields["plan"][:180], "topics": fields.get("topics", "")}


def suggestions(docs, terms, limit):
    choices = []
    for doc in docs:
        row = doc.raw or {}
        if not row.get("plan"):
            continue
        topics = set(TOKEN_RE.findall(row["topics"].lower()))
        words = set(_tokenize(row["plan"]))
        hits = {t for t in terms if len(t) >= 3 and t in topics}
        extra = {t for t in terms if len(t) >= 4 and t in words}
        if terms and not hits and len(extra) < 2:
            continue
        choices.append((3 * len(hits) + len(extra), doc.recency_key, row))
    choices.sort(key=lambda hit: hit[:2], reverse=True)
    return [row for _, _, row in choices[:limit]]


def plan_summary(root, terms, limit):
    rows = suggestions(collect_inbox(root), terms, limit)
    if terms:
        return rows
    # Personal context is read only for an explicit, unfiltered plans request.
    for name in ("active-focus", "user-profile"):
        path = root / "memory" / (name + ".md")
        if path.is_symlink() or not path.is_file():
            continue
        text = _read_head(path, 160)
        if name == "user-profile":
            section = re.search(r"(?ms)^## (?:Current Goals|Goals|Цели)\s*\n(.*?)(?=^## |\Z)", text)
            if not section:
                continue
            lines = [s for s in section[1].splitlines() if s.startswith("- ")
                     and "Workflow**" not in s and "(unset" not in s][:6]
        else:
            lines = [s for s in text.splitlines() if s.strip() and not s.startswith(("#", ">"))
                     and "(unset" not in s and not s.startswith("- [x]")][-2:]
        for line in lines:
            rows.append({"file": "memory/" + path.name, "plan": line.strip().removeprefix("- ")[:200]})
    return rows


def collect_inbox(repo_root: Path = REPO_ROOT) -> list[SearchDoc]:
    inbox_dir = repo_root / "inbox"
    if not inbox_dir.is_dir():
        return []
    docs: list[SearchDoc] = []
    for md_file in sorted(inbox_dir.glob("*.md"), reverse=True):
        if md_file.name.upper() == "README.MD" or md_file.is_symlink():
            continue
        head = _read_head(md_file, max_lines=40)
        rel = md_file.relative_to(repo_root).as_posix()
        lines = head.splitlines()
        title = next((line.lstrip("# ").strip() for line in lines if line.startswith("#")), md_file.name)
        if "-session-" in md_file.stem and lines and lines[0].startswith("# Session Draft: "):
            # Exclude generated metadata and the standard footer from search.
            footer = ["## Next", "- Review during `/distill-session` and promote durable insights to `knowledge/` or `journal/`, then remove this draft."]
            if lines[-2:] == footer:
                lines = lines[:-2]
            metadata = ("- **Conversation**:", "- **Context**:", "- **Tool steps**:")
            head = "\n".join(line for line in lines[1:] if not line.startswith(metadata))
            head = head.replace("- **Initial request**: ", "", 1)
        docs.append(
            SearchDoc(
                scope="inbox",
                title_tokens=_tokenize(f"{title} {rel}"),
                body_tokens=_tokenize(head),
                render_text=f"- {title} -> {rel}",
                recency_key=md_file.stem,
                raw={"title": title, "file": rel, **plan_fields(head)},
            )
        )
    return docs


def _split_markdown_h2(text: str) -> list[str]:
    sections: list[str] = []
    cur: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("## "):
            if cur:
                sections.append("\n".join(cur))
            cur = [line]
        else:
            cur.append(line)
    if cur:
        sections.append("\n".join(cur))
    return sections


def collect_journal(terms: list[str], max_daily: int = 180, repo_root: Path = REPO_ROOT) -> list[SearchDoc]:
    journal_dir = repo_root / "journal"
    if not journal_dir.is_dir():
        return []
    all_md = [p for p in journal_dir.rglob("*.md") if p.name.upper() != "README.MD"]
    summaries = sorted((p for p in all_md if p.name.upper() == "SUMMARY.MD"), key=lambda p: p.parent.name, reverse=True)
    dailies = sorted((p for p in all_md if p.name.upper() != "SUMMARY.MD"), key=lambda p: p.name, reverse=True)
    if max_daily > 0:
        dailies = dailies[:max_daily]
    files = summaries + dailies
    docs: list[SearchDoc] = []
    for j_file in files:
        text = j_file.read_text(encoding="utf-8", errors="replace")
        sections = _split_markdown_h2(text)
        rel = j_file.relative_to(repo_root).as_posix()
        for sec in sections:
            sec = sec.strip()
            if not sec.startswith("## "):
                continue
            lines = sec.splitlines()
            heading = lines[0].lstrip("# ").strip()
            keywords_line = next(
                (l.strip() for l in lines[1:6] if l.lower().startswith(("keywords:", "- **keywords**", "tags:"))),
                "",
            )
            snippets = []
            for l in lines[1:]:
                ls = l.strip()
                if not ls or ls == keywords_line:
                    continue
                line_toks = _tokenize(ls)
                if any((t in line_toks) or any(_fuzzy_token_match(t, tok) for tok in line_toks) for t in terms):
                    snippets.append(ls)
                    if len(snippets) >= 2:
                        break
            is_summary = j_file.name.upper() == "SUMMARY.MD"
            date_label = f"{j_file.parent.name} SUMMARY" if is_summary else j_file.stem
            recency = f"{j_file.parent.name}-99" if is_summary else j_file.stem

            entry = f"- [{date_label}] {heading} ({rel})"
            if keywords_line:
                entry += f"\n  {keywords_line}"
            for snip in snippets:
                entry += f"\n  > {snip[:160]}"

            docs.append(
                SearchDoc(
                    scope="journal",
                    title_tokens=_tokenize(f"{heading} {keywords_line} {date_label}"),
                    body_tokens=_tokenize("\n".join(lines[1:])),
                    render_text=entry,
                    compact_text=f"- [{date_label}] {heading} -> {rel}",
                    recency_key=recency,
                    multiplier=1.15 if is_summary else 1.0,
                    raw={"date": j_file.parent.name if is_summary else j_file.stem, "heading": heading, "file": rel, "keywords": keywords_line},
                )
            )
    return docs


def render_timeline(target: str, window: int = 3, as_json: bool = False, repo_root: Path = REPO_ROOT) -> int:
    """Show chronological journal neighbors around a YYYY-MM-DD date or journal path."""
    journal_dir = repo_root / "journal"
    if not journal_dir.is_dir():
        print("No journal directory found.", file=sys.stderr)
        return 1

    stem = Path(target).stem if target.lower().endswith(".md") else target.strip()
    norm_target = target.strip().replace("\\", "/").lstrip("./")
    daily_files = sorted(
        (p for p in journal_dir.rglob("*.md") if re.match(r"^\d{4}-\d{2}-\d{2}$", p.stem)),
        key=lambda p: p.stem,
    )
    exact = next(
        (p for p in daily_files if p.stem == stem or p.relative_to(repo_root).as_posix() == norm_target),
        None,
    )
    if exact is None:
        try:
            target_date = datetime.date.fromisoformat(stem)
        except ValueError:
            print(f"Invalid --timeline target '{target}'. Expected YYYY-MM-DD or daily journal path.", file=sys.stderr)
            return 1
    else:
        target_date = datetime.date.fromisoformat(exact.stem)

    if not daily_files:
        if as_json:
            print(json.dumps({"anchor": stem, "timeline": []}, ensure_ascii=False, indent=2))
        else:
            print("No dated journal entries found.")
        return 0

    anchor_idx = (
        daily_files.index(exact)
        if exact is not None
        else min(
            range(len(daily_files)),
            key=lambda i: abs((datetime.date.fromisoformat(daily_files[i].stem) - target_date).days),
        )
    )

    start = max(0, anchor_idx - window)
    end = min(len(daily_files), anchor_idx + window + 1)
    selected = daily_files[start:end]

    timeline_items: list[dict] = []
    for p in selected:
        rel = p.relative_to(repo_root).as_posix()
        text = p.read_text(encoding="utf-8", errors="replace")
        sections: list[dict] = []
        for sec in re.split(r"(?m)^(?=##\s+)", text):
            sec = sec.strip()
            if not sec.startswith("## "):
                continue
            lines = sec.splitlines()
            heading = lines[0].lstrip("# ").strip()
            kw = next((l.strip() for l in lines[1:6] if l.lower().startswith(("keywords:", "- **keywords**", "tags:"))), "")
            sections.append({"heading": heading, "keywords": kw})
        timeline_items.append({"date": p.stem, "file": rel, "anchor": p == daily_files[anchor_idx], "sections": sections})

    if as_json:
        print(json.dumps({"anchor": stem, "timeline": timeline_items}, ensure_ascii=False, indent=2))
        return 0

    print(f"## timeline around {daily_files[anchor_idx].stem} ({len(timeline_items)} day(s))")
    for item in timeline_items:
        marker = " [ANCHOR]" if item["anchor"] else ""
        print(f"- {item['date']}{marker} -> {item['file']}")
        for sec in item["sections"]:
            kw = f" ({sec['keywords']})" if sec["keywords"] else ""
            print(f"  * {sec['heading']}{kw}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic BM25 search across Locus without loading full files.")
    parser.add_argument("query", nargs="?", default="", help="Keywords to search for (optional with --timeline)")
    parser.add_argument("--scope", default="all", help="Comma-separated scopes: knowledge,docs,skills,inbox,journal, or all")
    parser.add_argument("--limit", type=int, default=5, help="Max results per scope (default: 5)")
    parser.add_argument("--domain", default="", help="Optional domain filter for knowledge cards")
    parser.add_argument("--active-only", action="store_true", help="Exclude superseded/deprecated/stale knowledge cards")
    parser.add_argument("--compact", action="store_true", help="Output 1-line compact index (minimal token cost)")
    parser.add_argument("--timeline", default="", help="Show chronological journal neighbors around a YYYY-MM-DD date or path")
    parser.add_argument("--window", type=int, default=3, help="Number of neighbor days on each side for --timeline (default: 3)")
    parser.add_argument("--budget", type=int, default=0, help="Max search text characters including newlines (0 = unlimited, excludes JSON and timeline)")
    parser.add_argument("--with-related", action="store_true", help="Include 1-hop related knowledge cards for top hits")
    parser.add_argument("--all-journal", action="store_true", help="Scan all daily journal files (default caps daily logs at 180 + all SUMMARY.md)")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Locus root directory (default: repository root)")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    parser.add_argument("--palace", help="Search core knowledge and skills plus one palace")
    parser.add_argument("--explain", action="store_true", help="Show scope selection on stderr")
    parser.add_argument("--context", default="", help="Knowledge project/activity filter")
    parser.add_argument("--type", choices=("pattern", "gotcha", "concept", "reference"), default="")
    parser.add_argument("--plans", action="store_true", help="Open Inbox plans, plus goals and focus without keywords")
    args = parser.parse_args()

    if args.limit <= 0:
        print("--limit must be a positive integer.", file=sys.stderr)
        return 1

    root = Path(args.root).resolve()

    local = []
    owner = None
    if args.palace is not None:
        import palaces
        if args.timeline or args.all_journal:
            parser.error("journal options are unavailable in palace mode")
        if args.scope == "all":
            args.scope = "knowledge,skills"
        if not set(args.scope.split(",")) <= {"knowledge", "skills"}:
            parser.error("palace mode supports knowledge and skills only")
        try:
            _, local = palaces.load(root, args.palace)
        except (ValueError, OSError):
            parser.error("unknown or invalid palace")
        prefix, sep, name = args.query.strip().partition("/")
        if sep and palaces.SLUG.fullmatch(prefix) and palaces.SLUG.fullmatch(name):
            if prefix not in ("core", args.palace):
                parser.error("skill ID outside selected palace")
            if "skills" not in args.scope.split(","):
                parser.error("qualified skill IDs require skills scope")
            owner = prefix
            args.scope = "skills"
            args.query = name
    if args.explain:
        print(f"palace={args.palace or 'none'} scope={args.scope} local_skills={len(local)}", file=sys.stderr)

    if args.timeline:
        return render_timeline(args.timeline, window=max(0, args.window), as_json=args.json, repo_root=root)

    terms = _query_terms(args.query)
    if args.plans or (args.scope == "all" and not args.palace and re.fullmatch(
            r"(?:какие (?:у (?:меня|нас) |там )?(?:были )?|мои |наши |покажи |что в )?(?:планы|планах|цели|plans)[?!. ]*",
            args.query.strip().lower())):
        if not args.plans:
            terms = []
        if args.palace or args.scope not in ("all", "inbox"):
            parser.error("--plans requires ordinary Inbox access")
        rows = (suggestions(collect_inbox(root), terms, args.limit)
                if args.scope == "inbox" else plan_summary(root, terms, args.limit))
        if args.json:
            print(json.dumps({"plans": rows}, ensure_ascii=False))
        else:
            text = "\n".join(f"- {r['plan']} -> {r['file']}" for r in rows) or "No open plans found."
            print(text[:max(0, args.budget - 1)] if args.budget else text)
        return 0
    if not terms:
        print("Empty query.", file=sys.stderr)
        return 1

    scopes = ALL_SCOPES if args.scope == "all" else tuple(s.strip() for s in args.scope.split(",") if s.strip())
    collectors = {
        "knowledge": lambda: collect_knowledge(args.domain, args.active_only, repo_root=root, card_type=args.type, context=args.context),
        "docs": lambda: collect_docs(repo_root=root),
        "skills": lambda: collect_skills(repo_root=root, local=local),
        "inbox": lambda: collect_inbox(repo_root=root),
        "journal": lambda: collect_journal(terms, max_daily=0 if args.all_journal else 180, repo_root=root),
    }

    reminders = []
    results_by_scope: dict[str, list[tuple[float, SearchDoc]]] = {}
    for scope in scopes:
        fn = collectors.get(scope)
        if not fn:
            print(f"Unknown scope: {scope}", file=sys.stderr)
            return 1
        candidates = fn()
        if owner:
            candidates = [
                doc for doc in candidates if doc.raw["name"] == args.query
                and doc.raw["file"].startswith("skills/" if owner == "core" else f"palaces/{owner}/")
            ]
        if scope == "inbox" and args.scope == "all" and not args.json:
            reminders = suggestions(candidates, terms, min(2, args.limit))
            candidates = [d for d in candidates if d.raw not in reminders]
        ranked = _bm25_rank(candidates, terms)
        if scope == "skills":
            # Route a full skill name before broader matches. Preserve BM25
            # scores and the relative order of all other results.
            name = args.query.strip().casefold()
            ranked.sort(key=lambda item: (item[1].raw or {}).get("name", "").casefold() != name)
        ranked = ranked[: args.limit]
        if ranked:
            results_by_scope[scope] = ranked

    related_raw: list[dict] = []
    related_lines: list[str] = []
    if args.with_related and "knowledge" in results_by_scope:
        all_k = collect_knowledge("", args.active_only, repo_root=root)
        by_id = {str((d.raw or {}).get("id", "")): d for d in all_k if (d.raw or {}).get("id")}
        shown_ids = {str((d.raw or {}).get("id", "")) for _, d in results_by_scope["knowledge"]}
        seen_rel: set[str] = set()
        for _, d in results_by_scope["knowledge"]:
            for rid in (d.raw or {}).get("related", []):
                if rid in shown_ids or rid in seen_rel or rid not in by_id:
                    continue
                rd = by_id[rid]
                if rd.status in ("superseded", "deprecated", "archived", "stale"):
                    continue
                seen_rel.add(rid)
                rraw = rd.raw or {}
                related_raw.append(rraw)
                related_lines.append(f"- [related] [{rid}] {rraw.get('title')} -> {rraw.get('file')}")
                if len(related_lines) >= 3:
                    break
            if len(related_lines) >= 3:
                break

    if args.json:
        payload: dict[str, object] = {
            "query": terms,
            "results": {
                scope: [
                    {"score": round(score, 3), **(doc.raw or {"text": doc.render_text})}
                    for score, doc in items
                ]
                for scope, items in results_by_scope.items()
            },
        }
        if args.with_related:
            payload["related"] = related_raw
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    # Keep each result intact, including multiline snippets. Charge the
    # section header with its first result so a tiny budget leaves no orphan.
    remaining = args.budget if args.budget > 0 else None

    def emit(text: str) -> bool:
        nonlocal remaining
        if remaining is not None:
            if len(text) + 1 > remaining:
                for marker in ("- ... (truncated by --budget)", "..."):
                    if len(marker) + 1 <= remaining:
                        print(marker)
                        break
                return False
            remaining -= len(text) + 1
        print(text)
        return True

    for row in reminders:
        if not emit(f"[Plan] {row['plan']} -> {row['file']}"):
            return 0
    if not results_by_scope and not reminders:
        emit(f"No matches in Locus for: {' '.join(terms)}")
        return 0

    for scope, items in results_by_scope.items():
        header = f"## {scope} ({len(items)})\n"
        for score, doc in items:
            body = doc.compact_text if (args.compact and doc.compact_text) else doc.render_text
            if not emit(f"{header}{body} [score:{score:.2f}]"):
                return 0
            header = ""

    if related_lines:
        emit("\n".join(["## related (1-hop)", *related_lines]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

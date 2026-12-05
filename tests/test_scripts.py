"""Lightweight stdlib unit tests for Locus scripts (audit-kb, search-kb, add-locus, connect, auto-log)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"


def _run(script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script_name), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


class LocusScriptsTest(unittest.TestCase):
    def test_audit_passes(self) -> None:
        res = _run("audit-kb.py")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("PASS:", res.stdout)

    def test_search_compact_and_budget(self) -> None:
        res = _run("search-kb.py", "tiered review", "--compact", "--budget", "220")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("tiered-review-gates.md", res.stdout)

    def test_search_with_related_expands_1hop(self) -> None:
        res = _run("search-kb.py", "progressive disclosure", "--scope", "knowledge", "--limit", "1", "--compact", "--with-related")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("## related (1-hop)", res.stdout)
        self.assertIn("context-economy.md", res.stdout)

    def test_search_timeline_empty_json_and_invalid_input(self) -> None:
        ok = _run("search-kb.py", "--timeline", "2026-12-03", "--json")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        payload = json.loads(ok.stdout)
        self.assertIsInstance(payload["timeline"], list)

        bad = _run("search-kb.py", "--timeline", "not-a-date")
        self.assertNotEqual(bad.returncode, 0)

    def test_connect_dry_run_lists_all_targets(self) -> None:
        res = _run("connect.py", "--target", "all")
        self.assertEqual(res.returncode, 0, res.stderr)
        for label in ("Antigravity / Gemini", "Claude Code", "OpenAI Codex", "OpenCode"):
            self.assertIn(label, res.stdout)

    def test_auto_log_deduplicates_in_temp_dir(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        auto_log = importlib.import_module("auto-log")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            p1 = auto_log.append_journal_entry(
                tmp_root,
                "Test Topic",
                ["First bullet"],
                keywords="alpha, beta",
                date_str="2026-12-04",
            )
            p2 = auto_log.append_journal_entry(
                tmp_root,
                "Test Topic",
                ["First bullet", "Second bullet"],
                keywords="alpha, beta",
                date_str="2026-12-04",
            )
            self.assertEqual(p1, p2)
            txt = p1.read_text(encoding="utf-8")
            self.assertEqual(txt.count("## Test Topic"), 1)
            self.assertEqual(txt.count("First bullet"), 1)
            self.assertIn("Second bullet", txt)

            p3 = auto_log.append_journal_entry(
                tmp_root,
                "Structured Topic",
                ["Updated file X"],
                keywords="ctx",
                date_str="2026-12-04",
                decisions=["Chose stdlib over SQLite"],
                gotchas=["Avoided duplicate entry"],
                verified=["7/7 tests OK"],
            )
            txt3 = p3.read_text(encoding="utf-8")
            self.assertIn("**Decisions & Rationale**:", txt3)
            self.assertIn("**Gotchas / Corrections**:", txt3)
            self.assertIn("**Verified**:", txt3)

    def test_auto_log_two_topics_preserve_headers_and_exact_heading(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        auto_log = importlib.import_module("auto-log")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            auto_log.append_journal_entry(
                tmp_root,
                "Auth Flow",
                ["Flow item"],
                date_str="2026-12-04",
                decisions=["Flow decision"],
            )
            auto_log.append_journal_entry(
                tmp_root,
                "Auth",
                ["Base item"],
                date_str="2026-12-04",
                decisions=["Base decision"],
                verified=["Base test OK"],
            )
            p = auto_log.append_journal_entry(
                tmp_root,
                "Auth",
                ["Extra base item"],
                date_str="2026-12-04",
                decisions=["Base decision 2"],
            )
            txt = p.read_text(encoding="utf-8")
            self.assertEqual(txt.count("**Decisions & Rationale**:"), 2)
            auth_pos = txt.index("## Auth\n")
            self.assertGreater(txt.index("Extra base item"), auth_pos)
            # Ensure Base decision 2 was inserted inside Decisions & Rationale, BEFORE **Verified**:
            self.assertLess(txt.index("Base decision 2", auth_pos), txt.index("**Verified**:", auth_pos))

    def test_audit_catches_secret_and_broken_link(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        audit_kb = importlib.import_module("audit-kb")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "knowledge" / "cards").mkdir(parents=True)
            (tmp_root / "knowledge" / "cards" / "bad.md").write_text(
                "# Bad\n\nSee [missing](./missing.md) and ghp_RealLookingSecretToken1234567890.\n",
                encoding="utf-8",
            )
            (tmp_root / "knowledge" / "cards" / "ok.md").write_text(
                "# OK\n\nPlaceholder ghp_example12345678901234567890.\n",
                encoding="utf-8",
            )
            secrets = audit_kb.audit_secrets(tmp_root)
            self.assertEqual(len(secrets), 1)
            self.assertIn("bad.md", secrets[0])
            _, _, link_errs = audit_kb.audit_markdown_links(tmp_root)
            self.assertEqual(len(link_errs), 1)
            self.assertIn("./missing.md", link_errs[0])

    def test_audit_index_shims_and_upgrade_only_scripts(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        audit_kb = importlib.import_module("audit-kb")
        upgrade = importlib.import_module("upgrade-locus")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "knowledge" / "cards").mkdir(parents=True)
            (tmp_root / "knowledge" / "cards" / "orphan.md").write_text("# Orphan\n", encoding="utf-8")
            (tmp_root / "knowledge" / "cards" / "a.md").write_text("# A\n", encoding="utf-8")
            (tmp_root / "knowledge" / "index.json").write_text(
                json.dumps([{"id": "card-a", "file": "knowledge/cards/a.md", "related": ["card-missing"]}]),
                encoding="utf-8",
            )
            _, idx_errs, _ = audit_kb.audit_index(tmp_root)
            self.assertTrue(any("card-missing" in e for e in idx_errs))
            self.assertTrue(any("orphan.md" in e for e in idx_errs))

            (tmp_root / "CLAUDE.md").write_text("\n".join(["line"] * 10), encoding="utf-8")
            _, shim_errs = audit_kb.audit_instruction_shims(tmp_root)
            self.assertTrue(any("CLAUDE.md" in e for e in shim_errs))

        with tempfile.TemporaryDirectory() as tmp_loc, tempfile.TemporaryDirectory() as tmp_up:
            loc, up = Path(tmp_loc), Path(tmp_up)
            (loc / "scripts").mkdir(parents=True)
            (loc / "skills" / "meta" / "onboard").mkdir(parents=True)
            (loc / "scripts" / "search-kb.py").write_text("# old\n", encoding="utf-8")
            (loc / "skills" / "meta" / "onboard" / "SKILL.md").write_text("# custom\n", encoding="utf-8")

            (up / "scripts").mkdir(parents=True)
            (up / "skills" / "meta" / "onboard").mkdir(parents=True)
            (up / "scripts" / "search-kb.py").write_text("# new\n", encoding="utf-8")
            (up / "skills" / "meta" / "onboard" / "SKILL.md").write_text("# upstream\n", encoding="utf-8")

            rep = upgrade.sync_from_source(loc, up, apply=True, backup=False, only="scripts")
            self.assertEqual(rep["updated"], ["scripts/search-kb.py"])
            self.assertEqual((loc / "skills" / "meta" / "onboard" / "SKILL.md").read_text(encoding="utf-8"), "# custom\n")

    def test_add_locus_creates_and_prevents_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            res = _run(
                "add-locus.py",
                "--root",
                str(tmp_root),
                "--kind",
                "gotchas",
                "--slug",
                "sample-bug",
                "--title",
                "Sample Bug",
                "--tags",
                "alpha,beta",
                "--recall-when",
                "on timeout",
                "--pinned",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue((tmp_root / "knowledge" / "gotchas" / "sample-bug.md").is_file())
            idx = json.loads((tmp_root / "knowledge" / "index.json").read_text(encoding="utf-8"))
            self.assertEqual(len(idx), 1)
            self.assertEqual(idx[0]["id"], "gotcha-sample-bug")
            self.assertEqual(idx[0]["recall_when"], ["on timeout"])
            self.assertTrue(idx[0]["pinned"])

            dup = _run(
                "add-locus.py",
                "--root",
                str(tmp_root),
                "--kind",
                "gotchas",
                "--slug",
                "sample-bug",
                "--title",
                "Sample Bug",
            )
            self.assertNotEqual(dup.returncode, 0)

    def test_upgrade_locus_preserves_user_data(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        upgrade = importlib.import_module("upgrade-locus")

        with tempfile.TemporaryDirectory() as tmp_loc, tempfile.TemporaryDirectory() as tmp_up:
            loc, up = Path(tmp_loc), Path(tmp_up)
            (loc / "memory").mkdir(parents=True)
            (loc / "scripts").mkdir(parents=True)
            (loc / "memory" / "user-profile.md").write_text("MY PERSONAL DATA\n", encoding="utf-8")
            (loc / "scripts" / "search-kb.py").write_text("# old version\n", encoding="utf-8")

            (up / "memory").mkdir(parents=True)
            (up / "scripts").mkdir(parents=True)
            (up / "memory" / "user-profile.md").write_text("BLANK TEMPLATE\n", encoding="utf-8")
            (up / "scripts" / "search-kb.py").write_text("# new version\n", encoding="utf-8")

            rep = upgrade.sync_from_source(loc, up, apply=True, backup=True, show_diff=True)
            self.assertEqual(rep["updated"], ["scripts/search-kb.py"])
            self.assertIn("+# new version", rep["diffs"]["scripts/search-kb.py"])
            self.assertEqual((loc / "scripts" / "search-kb.py").read_text(encoding="utf-8"), "# new version\n")
            self.assertTrue((loc / "scripts" / "search-kb.py.pre-upgrade.bak").is_file())
            self.assertEqual((loc / "memory" / "user-profile.md").read_text(encoding="utf-8"), "MY PERSONAL DATA\n")

    def test_connect_posix_paths_and_disconnect(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        connect = importlib.import_module("connect")

        block = connect._build_block(Path("C:/Users/Test/Locus"))
        self.assertNotIn("\\", block)
        self.assertIn("C:/Users/Test/Locus/scripts/search-kb.py", block)

        existing = "# Existing rules\n\nKeep me.\n"
        updated = connect._upsert_block(existing, block)
        self.assertIn(connect.START_MARKER, updated)
        cleaned, changed = connect._remove_block(updated)
        self.assertTrue(changed)
        self.assertEqual(cleaned, existing)
        _, changed_again = connect._remove_block(cleaned)
        self.assertFalse(changed_again)

    def test_search_russian_inflections_and_fuzzy_match(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        search_kb = importlib.import_module("search-kb")

        self.assertTrue(search_kb._fuzzy_token_match("настройки", "настройка"))
        self.assertTrue(search_kb._fuzzy_token_match("сессию", "сессия"))
        self.assertTrue(search_kb._fuzzy_token_match("entries", "entry"))
        self.assertFalse(search_kb._fuzzy_token_match("тест", "текст"))

    def test_upgrade_locus_syncs_skill_subfiles(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        upgrade = importlib.import_module("upgrade-locus")

        with tempfile.TemporaryDirectory() as tmp_loc, tempfile.TemporaryDirectory() as tmp_up:
            loc, up = Path(tmp_loc), Path(tmp_up)
            ref_up = up / "skills" / "engineering" / "code-review" / "references"
            ref_up.mkdir(parents=True)
            (ref_up / "checklist.md").write_text("# Checklist\n", encoding="utf-8")

            rep = upgrade.sync_from_source(loc, up, apply=True, only="skills")
            self.assertEqual(rep["added"], ["skills/engineering/code-review/references/checklist.md"])
            self.assertTrue((loc / "skills" / "engineering" / "code-review" / "references" / "checklist.md").is_file())

    def test_audit_schema_cycles_inline_code_and_inbox_date(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        audit_kb = importlib.import_module("audit-kb")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "knowledge" / "cards").mkdir(parents=True)
            (tmp_root / "knowledge" / "cards" / "a.md").write_text(
                "# A\n\nInline `[ok](./missing.md)` and real [bad](no-dot-missing.md).\n",
                encoding="utf-8",
            )
            (tmp_root / "knowledge" / "cards" / "b.md").write_text("# B\n", encoding="utf-8")
            (tmp_root / "knowledge" / "index.json").write_text(
                json.dumps([
                    {"id": "card-a", "file": "knowledge/cards/a.md", "tags": None, "superseded_by": "card-b", "related": ["card-a"]},
                    {"id": "card-b", "file": "knowledge/cards/b.md", "level": "INVALID", "superseded_by": "card-a"},
                ]),
                encoding="utf-8",
            )
            _, idx_errs, _ = audit_kb.audit_index(tmp_root)
            self.assertTrue(any("'tags' must be a list of strings" in e for e in idx_errs))
            self.assertTrue(any("invalid 'level'" in e for e in idx_errs))
            self.assertTrue(any("cannot reference itself" in e for e in idx_errs))
            self.assertTrue(any("cycle detected" in e for e in idx_errs))

            _, _, link_errs = audit_kb.audit_markdown_links(tmp_root)
            self.assertEqual(len(link_errs), 1)
            self.assertIn("no-dot-missing.md", link_errs[0])

            (tmp_root / "inbox").mkdir()
            (tmp_root / "inbox" / "2020-01-01-old.md").write_text("# Old\n", encoding="utf-8")
            lint_warns = audit_kb.lint_wiki_health(tmp_root)
            self.assertTrue(any("stale inbox note" in w and "2020-01-01-old.md" in w for w in lint_warns))

    def test_search_json_related_full_skills_and_timeline_exact(self) -> None:
        res = _run("search-kb.py", "progressive disclosure", "--scope", "knowledge", "--limit", "1", "--with-related", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(any(r.get("id") == "pattern-context-economy" for r in payload.get("related", [])))

        ru_skill = _run("search-kb.py", "Давай честно", "--scope", "skills", "--compact")
        self.assertEqual(ru_skill.returncode, 0, ru_skill.stderr)
        self.assertIn("humanizer", ru_skill.stdout)

        bad_tl = _run("search-kb.py", "--timeline", "2026-12")
        self.assertNotEqual(bad_tl.returncode, 0)

    def test_add_locus_rejects_unknown_related_and_auto_log_adds_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "knowledge").mkdir(parents=True)
            (tmp_root / "knowledge" / "index.json").write_text("[]", encoding="utf-8")
            bad = _run(
                "add-locus.py",
                "--root", str(tmp_root),
                "--kind", "cards",
                "--slug", "x",
                "--title", "X",
                "--related", "card-missing",
            )
            self.assertNotEqual(bad.returncode, 0)

        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        auto_log = importlib.import_module("auto-log")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            auto_log.append_journal_entry(tmp_root, "Topic", [], date_str="2026-12-04", decisions=["Dec 1"])
            p = auto_log.append_journal_entry(tmp_root, "Topic", ["Change 1"], date_str="2026-12-04")
            txt = p.read_text(encoding="utf-8")
            self.assertIn("- **Changes**:", txt)
            self.assertIn("  - Change 1", txt)

    def test_session_hooks_start_and_stop(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        hook_common = importlib.import_module("hook_common")
        hook_start = importlib.import_module("hook-session-start")
        hook_stop = importlib.import_module("hook-session-stop")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "hubs").mkdir()
            (tmp_root / "hubs" / "alpha.md").write_text("# Alpha Hub\n", encoding="utf-8")
            (tmp_root / "hubs" / "ai.md").write_text("# AI Hub\n", encoding="utf-8")
            (tmp_root / "knowledge").mkdir()
            (tmp_root / "knowledge" / "index.json").write_text(
                json.dumps([
                    {"id": "gotcha-alpha", "title": "Alpha Gotcha", "domain": "alpha", "level": "MUST", "file": "knowledge/gotchas/alpha.md"},
                    {"id": "card-agentic", "title": "Agentic Card", "domain": "agentic-ai", "level": "MUST", "file": "knowledge/cards/agentic.md"},
                    {"id": "card-other", "title": "Other Card", "domain": "beta", "level": "SHOULD", "file": "knowledge/cards/other.md"},
                ]),
                encoding="utf-8",
            )

            # Substring "ai" inside "main" must NOT falsely match hubs/ai.md
            hub_main, _, _ = hook_common.infer_context(["/work/main-app"], None, root=tmp_root)
            self.assertIsNone(hub_main)

            # Drive root and string workspacePaths edge cases
            _, _, lbl_drive = hook_common.infer_context(["D:\\"], None, root=tmp_root)
            self.assertEqual(lbl_drive, "D:")
            _, dom_hyphen, _ = hook_common.infer_context("/work/agentic-ai", None, root=tmp_root, cards=hook_common.load_index(tmp_root))
            self.assertIn("agentic-ai", dom_hyphen)

            out = hook_start.build_session_start_payload(
                {"workspacePaths": ["/work/alpha-service"], "cwd": "/work/alpha-service"},
                root=tmp_root,
            )
            msg = out["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("hubs/alpha.md", msg)
            self.assertIn("Alpha Gotcha", msg)
            self.assertNotIn("Other Card", msg)

            # Real Antigravity transcript format: <USER_REQUEST>, args (with JSON-encoded Path), GENERIC error
            tfile = tmp_root / "transcript.jsonl"
            tfile.write_text(
                "\n".join([
                    json.dumps({"type": "USER_INPUT", "content": "<USER_REQUEST>\nFix AIzaSyDummyKey1234567890123456789012345\n</USER_REQUEST>\n<USER_SETTINGS_CHANGE>ignore</USER_SETTINGS_CHANGE>"}),
                    json.dumps({"type": "PLANNER_RESPONSE", "status": "DONE", "tool_calls": [{"name": "edit_file", "args": {"Path": "\"D:\\\\work\\\\alpha\\\\app.py\""}}]}),
                    json.dumps({"type": "GENERIC", "status": "DONE", "content": "Command exited with code 1"}),
                ]),
                encoding="utf-8",
            )
            draft = hook_stop.process_session_stop(
                {
                    "conversationId": "abc12345-0000-0000",
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": False,
                    "workspacePaths": ["/work/alpha-service"],
                    "transcriptPath": str(tfile),
                },
                root=tmp_root,
                today="2026-12-04",
            )
            self.assertIsNotNone(draft)
            draft_txt = draft.read_text(encoding="utf-8")
            self.assertIn("[REDACTED]", draft_txt)
            self.assertNotIn("AIzaSyDummyKey", draft_txt)
            self.assertNotIn("<USER_SETTINGS_CHANGE>", draft_txt)
            self.assertIn("D:\\work\\alpha\\app.py", draft_txt)
            self.assertIn("Command exited with code 1", draft_txt)

            # Guards: continuationActive, non-NO_TOOL_CALL, unsafe conv_id, already journaled, worker without USER_INPUT
            self.assertIsNone(hook_stop.process_session_stop({"continuationActive": True, "terminationReason": "NO_TOOL_CALL"}, root=tmp_root))
            self.assertIsNone(hook_stop.process_session_stop({"continuationActive": False, "terminationReason": "ERROR"}, root=tmp_root))
            self.assertIsNone(hook_stop.process_session_stop({"conversationId": "---", "terminationReason": "NO_TOOL_CALL", "transcriptPath": str(tfile)}, root=tmp_root))

            jdir = tmp_root / "journal" / "2026-12"
            jdir.mkdir(parents=True)
            (jdir / "2026-12-04.md").write_text("- logged abc12345\n", encoding="utf-8")
            self.assertIsNone(hook_stop.process_session_stop({"conversationId": "abc12345-0000", "terminationReason": "NO_TOOL_CALL", "transcriptPath": str(tfile)}, root=tmp_root, today="2026-12-04"))

            tworker = tmp_root / "worker.jsonl"
            tworker.write_text(json.dumps({"type": "PLANNER_RESPONSE", "status": "DONE", "tool_calls": [{"name": "edit_file", "args": {"Path": "x.py"}}]}), encoding="utf-8")
            self.assertIsNone(hook_stop.process_session_stop({"conversationId": "wrk99999", "terminationReason": "NO_TOOL_CALL", "transcriptPath": str(tworker)}, root=tmp_root, today="2026-12-04"))

    def test_auto_log_focus_preserves_sections_and_fences_and_per_block_dedup(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        auto_log = importlib.import_module("auto-log")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            focus_path = tmp_root / "memory" / "active-focus.md"
            focus_path.parent.mkdir(parents=True)
            focus_path.write_text(
                "# Active Focus\n\n- **Updated**: 2026-12-01\n- **Current Milestone**: Old focus\n\n## Next Steps\n- Keep this task\n",
                encoding="utf-8",
            )
            auto_log.update_active_focus(tmp_root, "New milestone", "2026-12-04")
            focus_txt = focus_path.read_text(encoding="utf-8")
            self.assertIn("- **Updated**: 2026-12-04", focus_txt)
            self.assertIn("- **Current Milestone**: New milestone", focus_txt)
            self.assertIn("## Next Steps", focus_txt)
            self.assertIn("- Keep this task", focus_txt)
            self.assertNotIn("Old focus", focus_txt)

            jdir = tmp_root / "journal" / "2026-12"
            jdir.mkdir(parents=True)
            jfile = jdir / "2026-12-04.md"
            jfile.write_text(
                "# 2026-12-04\n\n"
                "## Fenced Topic\n"
                "- **Changes**:\n"
                "  - Initial\n\n"
                "```markdown\n"
                "## Fake Heading Inside Fence\n"
                "```\n\n"
                "## Next Topic\n"
                "- **Changes**:\n"
                "  - Unrelated\n",
                encoding="utf-8",
            )
            auto_log.append_journal_entry(
                tmp_root,
                "Fenced Topic",
                [],
                date_str="2026-12-04",
                decisions=["Same item"],
                verified=["Same item"],
            )
            auto_log.append_journal_entry(
                tmp_root,
                "Fenced Topic",
                [],
                date_str="2026-12-04",
                decisions=["Same item", "Second decision"],
            )
            jtxt = jfile.read_text(encoding="utf-8")
            self.assertIn("## Fake Heading Inside Fence", jtxt)
            self.assertLess(jtxt.index("Second decision"), jtxt.index("## Next Topic"))
            # Same item allowed once in Decisions and once in Verified (per-block dedup)
            self.assertEqual(jtxt.count("  - Same item"), 2)

    def test_hooks_filter_inactive_must_cards_and_detect_edit_tools(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        hook_start = importlib.import_module("hook-session-start")
        hook_stop = importlib.import_module("hook-session-stop")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "knowledge").mkdir()
            (tmp_root / "knowledge" / "index.json").write_text(
                json.dumps([
                    {"id": "card-active", "title": "Active MUST", "domain": "alpha", "level": "MUST", "status": "active", "file": "knowledge/cards/a.md"},
                    {"id": "card-stale", "title": "Stale MUST", "domain": "alpha", "level": "MUST", "status": "stale", "file": "knowledge/cards/s.md"},
                    {"id": "card-sup", "title": "Superseded MUST", "domain": "alpha", "level": "MUST", "status": "superseded", "file": "knowledge/cards/u.md"},
                    {"id": "card-arch", "title": "Archived MUST", "domain": "alpha", "level": "MUST", "status": "archived", "file": "knowledge/cards/r.md"},
                ]),
                encoding="utf-8",
            )
            for payload_in in (
                {"workspacePaths": ["/work/alpha-app"], "cwd": "/work/alpha-app"},
                {"workspacePaths": ["/work/unrelated"], "cwd": "/work/unrelated"},
            ):
                out = hook_start.build_session_start_payload(payload_in, root=tmp_root)
                msg = out["injectSteps"][0]["systemMessage"]["systemMessage"]
                self.assertIn("Active MUST", msg)
                self.assertNotIn("Stale MUST", msg)
                self.assertNotIn("Superseded MUST", msg)
                self.assertNotIn("Archived MUST", msg)

            tfile = tmp_root / "transcript_tools.jsonl"
            tfile.write_text(
                "\n".join([
                    json.dumps({"type": "USER_INPUT", "content": "<USER_REQUEST>\nUpdate files\n</USER_REQUEST>"}),
                    json.dumps({"type": "PLANNER_RESPONSE", "status": "DONE", "tool_calls": [
                        {"name": "replace_file_content", "args": {"TargetFile": "/work/a.py"}},
                        {"name": "Edit", "args": {"file_path": "/work/b.py"}},
                        {"name": "Write", "args": {"path": "/work/c.py"}},
                    ]}),
                ]),
                encoding="utf-8",
            )
            draft = hook_stop.process_session_stop(
                {
                    "conversationId": "tools1234",
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": False,
                    "workspacePaths": ["/work"],
                    "transcriptPath": str(tfile),
                },
                root=tmp_root,
                today="2026-12-04",
            )
            self.assertIsNotNone(draft)
            draft_txt = draft.read_text(encoding="utf-8")
            self.assertIn("/work/a.py", draft_txt)
            self.assertIn("/work/b.py", draft_txt)
            self.assertIn("/work/c.py", draft_txt)

    def test_audit_and_search_root_ranking_and_related_filtering(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        search_kb = importlib.import_module("search-kb")
        self.assertFalse(search_kb._fuzzy_token_match("проверка", "провод"))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
            (tmp_root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
            (tmp_root / "GEMINI.md").write_text("@AGENTS.md\n", encoding="utf-8")
            (tmp_root / ".cursorrules").write_text("Follow AGENTS.md.\n", encoding="utf-8")
            (tmp_root / "docs").mkdir()
            (tmp_root / "docs" / "INDEX.md").write_text("# Docs\n", encoding="utf-8")
            (tmp_root / "knowledge" / "cards").mkdir(parents=True)
            (tmp_root / "knowledge" / "cards" / "exact.md").write_text("# Exact\n\nContains alpha token.\n", encoding="utf-8")
            (tmp_root / "knowledge" / "cards" / "fuzzy.md").write_text("# Fuzzy\n\nContains alphabet alphanumeric alphabetical.\n", encoding="utf-8")
            (tmp_root / "knowledge" / "cards" / "rel-ok.md").write_text("# Rel OK\n\nActive related card.\n", encoding="utf-8")
            (tmp_root / "knowledge" / "cards" / "rel-sup.md").write_text("# Rel Sup\n\nSuperseded related card.\n", encoding="utf-8")
            (tmp_root / "knowledge" / "index.json").write_text(
                json.dumps([
                    {"id": "card-exact", "title": "Exact Card", "file": "knowledge/cards/exact.md", "status": "active", "related": ["card-rel-ok", "card-rel-sup"]},
                    {"id": "card-fuzzy", "title": "Fuzzy Card", "file": "knowledge/cards/fuzzy.md", "status": "active"},
                    {"id": "card-rel-ok", "title": "Active Related", "file": "knowledge/cards/rel-ok.md", "status": "active"},
                    {"id": "card-rel-sup", "title": "Superseded Related", "file": "knowledge/cards/rel-sup.md", "status": "superseded", "superseded_by": "card-rel-ok"},
                ]),
                encoding="utf-8",
            )

            audit_res = _run("audit-kb.py", "--root", str(tmp_root), "--strict")
            self.assertEqual(audit_res.returncode, 0, audit_res.stdout + audit_res.stderr)
            self.assertIn("PASS:", audit_res.stdout)

            search_res = _run("search-kb.py", "--root", str(tmp_root), "alpha", "--scope", "knowledge", "--limit", "1", "--with-related", "--json")
            self.assertEqual(search_res.returncode, 0, search_res.stderr)
            payload = json.loads(search_res.stdout)
            hits = payload["results"]["knowledge"]
            self.assertEqual(hits[0]["id"], "card-exact")
            rel_ids = [r["id"] for r in payload.get("related", [])]
            self.assertIn("card-rel-ok", rel_ids)
            self.assertNotIn("card-rel-sup", rel_ids)

    def test_upgrade_locus_warns_on_gitignore_drift_and_preserves_backup(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        upgrade = importlib.import_module("upgrade-locus")

        with tempfile.TemporaryDirectory() as tmp_loc, tempfile.TemporaryDirectory() as tmp_up:
            loc, up = Path(tmp_loc), Path(tmp_up)
            (loc / "scripts").mkdir(parents=True)
            (up / "scripts").mkdir(parents=True)
            (loc / "scripts" / "search-kb.py").write_text("# v1\n", encoding="utf-8")
            (loc / "scripts" / "search-kb.py.pre-upgrade.bak").write_text("# original backup\n", encoding="utf-8")
            (up / "scripts" / "search-kb.py").write_text("# v2\n", encoding="utf-8")
            (loc / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
            (up / ".gitignore").write_text("*.pyc\ninbox/*-session-*.md\n", encoding="utf-8")

            rep = upgrade.sync_from_source(loc, up, apply=True, backup=True)
            self.assertTrue(any(".gitignore" in w and "inbox/*-session-*.md" in w for w in rep["warnings"]))
            self.assertEqual((loc / "scripts" / "search-kb.py.pre-upgrade.bak").read_text(encoding="utf-8"), "# original backup\n")
            self.assertTrue((loc / "scripts" / "search-kb.py.pre-upgrade.1.bak").is_file())
            self.assertTrue(any("pre-upgrade.bak" in w for w in rep["warnings"]))

    def test_hooks_claude_and_codex_formats(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        hook_start = importlib.import_module("hook-session-start")
        hook_stop = importlib.import_module("hook-session-stop")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / "knowledge").mkdir()
            (tmp_root / "knowledge" / "index.json").write_text(
                json.dumps([
                    {"id": "card-1", "title": "Alpha Rule", "domain": "alpha", "level": "MUST", "status": "active", "file": "knowledge/cards/a.md"},
                ]),
                encoding="utf-8",
            )
            claude_out = hook_start.build_session_start_payload(
                {"hook_event_name": "SessionStart", "session_id": "sess_abc123", "cwd": "/work/alpha"},
                root=tmp_root,
            )
            self.assertIn("hookSpecificOutput", claude_out)
            self.assertEqual(claude_out["hookSpecificOutput"]["hookEventName"], "SessionStart")
            self.assertIn("Alpha Rule", claude_out["hookSpecificOutput"]["additionalContext"])

            codex_out = hook_start.build_session_start_payload(
                {"hook_event_name": "SessionStart", "session_id": "cdx_1234", "cwd": "/work/alpha", "model": "gpt-5"},
                root=tmp_root,
            )
            self.assertIn("hookSpecificOutput", codex_out)
            self.assertIn("Alpha Rule", codex_out["hookSpecificOutput"]["additionalContext"])

            # Claude Code JSONL transcript
            ct = tmp_root / "claude.jsonl"
            ct.write_text(
                "\n".join([
                    json.dumps({"type": "user", "message": {"role": "user", "content": "Fix auth bug"}}),
                    json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                        {"type": "tool_use", "name": "Edit", "input": {"file_path": "/work/alpha/auth.py"}}
                    ]}}),
                ]),
                encoding="utf-8",
            )
            self.assertIsNone(
                hook_stop.process_session_stop(
                    {"hook_event_name": "Stop", "session_id": "sess_abc123", "stop_hook_active": True, "transcript_path": str(ct)},
                    root=tmp_root,
                    today="2026-12-04",
                )
            )
            cdraft = hook_stop.process_session_stop(
                {"hook_event_name": "Stop", "session_id": "sess_abc123", "stop_hook_active": False, "cwd": "/work/alpha", "transcript_path": str(ct)},
                root=tmp_root,
                today="2026-12-04",
            )
            self.assertIsNotNone(cdraft)
            ctxt = cdraft.read_text(encoding="utf-8")
            self.assertIn("Fix auth bug", ctxt)
            self.assertIn("/work/alpha/auth.py", ctxt)

            # Codex JSONL transcript
            xt = tmp_root / "codex.jsonl"
            xt.write_text(
                "\n".join([
                    json.dumps({"type": "event_msg", "payload": {"type": "user_message", "message": "Refactor router"}}),
                    json.dumps({"type": "response_item", "payload": {"type": "function_call", "name": "write_file", "arguments": json.dumps({"path": "/work/alpha/router.py"})}}),
                ]),
                encoding="utf-8",
            )
            xdraft = hook_stop.process_session_stop(
                {"hook_event_name": "Stop", "session_id": "cdx998877", "model": "gpt-5", "cwd": "/work/alpha", "transcript_path": str(xt)},
                root=tmp_root,
                today="2026-12-04",
            )
            self.assertIsNotNone(xdraft)
            xtxt = xdraft.read_text(encoding="utf-8")
            self.assertIn("Refactor router", xtxt)
            self.assertIn("/work/alpha/router.py", xtxt)

    def test_search_kb_multiline_skill_description(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        search_kb = importlib.import_module("search-kb")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            skills_dir = tmp_root / "skills"
            for slug, content in (
                (
                    "folded",
                    "---\nname: folded-skill\ndescription: >-\n  First folded line\n  second folded line\n---\n# Body\n",
                ),
                (
                    "literal",
                    "---\nname: literal-skill\ndescription: |\n  First literal line\n  second literal line\n---\n# Body\n",
                ),
                (
                    "continued",
                    "---\nname: continued-skill\ndescription: Inline start\n  indented continuation\n---\n# Body\n",
                ),
                (
                    "single",
                    "---\nname: single-skill\ndescription: Single line summary\n---\n# Body\n",
                ),
            ):
                d = skills_dir / slug
                d.mkdir(parents=True)
                (d / "SKILL.md").write_text(content, encoding="utf-8")

            docs = {d.raw["name"]: d for d in search_kb.collect_skills(tmp_root)}
            self.assertEqual(docs["folded-skill"].raw["description"], "First folded line second folded line")
            self.assertEqual(docs["literal-skill"].raw["description"], "First literal line second literal line")
            self.assertEqual(docs["continued-skill"].raw["description"], "Inline start indented continuation")
            self.assertEqual(docs["single-skill"].raw["description"], "Single line summary")

    def test_audit_kb_skill_frontmatter_and_skill_script_secrets(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        audit_kb = importlib.import_module("audit-kb")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            ok_dir = tmp_root / "skills" / "ok"
            ok_dir.mkdir(parents=True)
            (ok_dir / "SKILL.md").write_text(
                "---\nname: ok-skill\ndescription: Short valid single-line description.\n---\n# Ok\n",
                encoding="utf-8",
            )

            long_dir = tmp_root / "skills" / "bloated"
            long_dir.mkdir(parents=True)
            (long_dir / "SKILL.md").write_text(
                f"---\nname: bloated-skill\ndescription: {'x' * 251}\n---\n# Bloated\n",
                encoding="utf-8",
            )

            multi_dir = tmp_root / "skills" / "multi"
            multi_dir.mkdir(parents=True)
            (multi_dir / "SKILL.md").write_text(
                "---\ndescription: >-\n  Multiline description\n---\n# Multi\n",
                encoding="utf-8",
            )
            (multi_dir / "helper.py").write_text(
                'TOKEN = "ghp_RealLookingSecretToken1234567890"\n',
                encoding="utf-8",
            )
            (multi_dir / "run.sh").write_text(
                'export API_KEY="sk-ant-RealLookingSecretKey12345678901234567890"\n',
                encoding="utf-8",
            )

            warnings = audit_kb.lint_wiki_health(tmp_root)
            self.assertFalse(any("skills/ok/SKILL.md" in w for w in warnings), warnings)
            self.assertTrue(any("skills/bloated/SKILL.md" in w and "251 chars > 250" in w for w in warnings), warnings)
            self.assertTrue(any("skills/multi/SKILL.md" in w and "missing or empty 'name'" in w for w in warnings), warnings)
            self.assertTrue(any("skills/multi/SKILL.md" in w and "must be single-line" in w for w in warnings), warnings)

            secret_errs = audit_kb.audit_secrets(tmp_root)
            self.assertTrue(any("skills/multi/helper.py" in e for e in secret_errs), secret_errs)
            self.assertTrue(any("skills/multi/run.sh" in e for e in secret_errs), secret_errs)

    def test_upgrade_locus_warns_when_core_doc_missing_from_index(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import importlib
        upgrade = importlib.import_module("upgrade-locus")

        self.assertIn("docs/on-demand-skills.md", upgrade.CORE_PATTERNS)

        with tempfile.TemporaryDirectory() as tmp_loc, tempfile.TemporaryDirectory() as tmp_up:
            loc, up = Path(tmp_loc), Path(tmp_up)
            (loc / "docs").mkdir(parents=True)
            (up / "docs").mkdir(parents=True)
            (up / "docs" / "on-demand-skills.md").write_text("# On-Demand Skills\n", encoding="utf-8")
            (loc / "docs" / "INDEX.md").write_text("# Docs Index\n", encoding="utf-8")

            rep = upgrade.sync_from_source(loc, up, apply=True, backup=False)
            self.assertIn("docs/on-demand-skills.md", rep["added"])
            self.assertTrue(
                any("docs/INDEX.md" in w and "docs/on-demand-skills.md" in w for w in rep["warnings"]),
                rep["warnings"],
            )

            (loc / "docs" / "INDEX.md").write_text(
                "# Docs Index\n- [On-Demand Skills](./on-demand-skills.md)\n",
                encoding="utf-8",
            )
            rep_ok = upgrade.sync_from_source(loc, up, apply=False, backup=False)
            self.assertFalse(any("docs/INDEX.md" in w for w in rep_ok["warnings"]), rep_ok["warnings"])


if __name__ == "__main__":
    unittest.main()

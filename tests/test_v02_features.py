import datetime as dt
import hashlib
import io
import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path

from agentmem.audit import audit
from agentmem.evaluation import evaluate
from agentmem.search import search
from agentmem.vault import ApprovalRequired, Vault, VaultError, verify_backup

TODAY = dt.date(2026, 12, 17)


class SupersedeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self.vault = Vault.init(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_supersede_keeps_history_and_passes_audit(self):
        old = self.vault.add_entry(
            "knowledge", "Cache key excludes lockfile", "Old rule.", tags=["ci"],
            source="handbook:v1", approve=True, today=TODAY, valid_from="2026-10-01")
        old_entry, new_entry = self.vault.supersede(
            old.id, "Cache key includes lockfile", "New rule.", source="handbook:v2",
            approve=True, today=TODAY, valid_from="2026-12-10")
        self.assertEqual(old_entry.status, "superseded")
        self.assertEqual(old_entry.meta["superseded_by"], new_entry.id)
        self.assertEqual(old_entry.meta["valid_to"], "2026-12-10")
        self.assertIn("status: superseded", old.path.read_text(encoding="utf-8"))
        self.assertIn(old.id, new_entry.meta["links"])
        self.assertEqual(new_entry.library, "knowledge")
        self.assertEqual(list(self.vault.entry_map()), ["KB-0001", "KB-0002"])
        report = audit(self.vault, today=TODAY, strict=True)
        self.assertTrue(report.ok(strict=True), report.format(strict=True))
        # Default recall hides the old fact; --all still finds it.
        ids = [h.entry.id for h in search(self.vault, "cache key lockfile")]
        self.assertIn("KB-0002", ids)
        self.assertNotIn("KB-0001", ids)
        ids_all = [h.entry.id for h in search(self.vault, "cache key lockfile", include_all=True)]
        self.assertIn("KB-0001", ids_all)

    def test_supersede_requires_approval_and_leaves_old_untouched(self):
        old = self.vault.add_entry(
            "knowledge", "Old fact", "Old body.", tags=["x"], source="s", approve=True, today=TODAY)
        with self.assertRaises(ApprovalRequired):
            self.vault.supersede(old.id, "New fact", "New body.", source="s", today=TODAY)
        self.assertEqual(self.vault.entry_map()[old.id].status, "active")
        self.assertFalse(any(e.id != old.id for e in self.vault.iter_entries()))

    def test_supersede_missing_or_inactive(self):
        with self.assertRaises(VaultError):
            self.vault.supersede("KB-9999", "T", "B", source="s", approve=True)
        old = self.vault.add_entry("experience", "One", "Body", source="s", today=TODAY)
        self.vault.supersede(old.id, "Two", "Body 2", source="s", today=TODAY)
        with self.assertRaises(VaultError):
            self.vault.supersede(old.id, "Three", "Body 3", source="s", today=TODAY)

    def test_supersede_resident_core_is_refused_with_clear_error(self):
        with self.assertRaises(VaultError) as ctx:
            self.vault.supersede("CORE-MEMORY", "New core", "New body", source="s", approve=True)
        self.assertIn("resident core files are edited directly", str(ctx.exception))
        self.assertEqual(list(self.vault.entry_map()), [])


class BackupVerifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self.vault = Vault.init(self.root)
        self.vault.add_entry("experience", "Backup entry", "Body", source="s", today=TODAY)
        self.backup = Path(self.tmp.name) / "b.tar.gz"
        self.vault.backup(self.backup)

    def tearDown(self):
        self.tmp.cleanup()

    def test_verify_passes_for_clean_backup(self):
        info = verify_backup(self.backup)
        self.assertTrue(info["ok"])
        self.assertEqual(info["entries"], 1)
        self.assertEqual(len(info["sha256"]), 64)

    def test_tampered_backup_fails_hash(self):
        with open(self.backup, "ab") as fh:
            fh.write(b"tamper")
        with self.assertRaises(VaultError):
            verify_backup(self.backup)

    def test_missing_sidecar_fails(self):
        Path(str(self.backup) + ".sha256").unlink()
        with self.assertRaises(VaultError):
            verify_backup(self.backup)

    def _tar_with_member(self, member_name: str) -> Path:
        path = Path(self.tmp.name) / "evil.tar.gz"
        with tarfile.open(path, "w:gz") as tar:
            info = tarfile.TarInfo(member_name)
            payload = b"x"
            info.size = len(payload)
            tar.addfile(info, io.BytesIO(payload))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        Path(str(path) + ".sha256").write_text(f"{digest}  {path.name}\n", encoding="utf-8")
        return path

    def test_unsafe_path_is_rejected(self):
        path = self._tar_with_member("../outside.txt")
        with self.assertRaises(VaultError):
            verify_backup(path)

    def test_absolute_path_is_rejected(self):
        path = self._tar_with_member("/tmp/outside.txt")
        with self.assertRaises(VaultError):
            verify_backup(path)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self.vault = Vault.init(self.root)
        self.vault.add_entry("knowledge", "Cache key includes lockfile hash",
                             "Use hashFiles in the CI cache key.", tags=["ci"],
                             source="handbook", approve=True, today=TODAY)
        self.vault.add_entry("experience", "Stale dependency restored",
                             "The cache missed the lockfile change.", tags=["ci"],
                             source="session", today=TODAY)
        self.queries = Path(self.tmp.name) / "queries.json"
        self.queries.write_text(json.dumps({
            "k": 3,
            "queries": [
                {"query": "cache key lockfile", "expect": ["KB-0001"]},
                {"query": "stale dependency", "expect": ["EXP-0001"]},
            ],
        }), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_eval_reports_perfect_recall(self):
        result = evaluate(self.vault, self.queries)
        self.assertTrue(result["ok"])
        self.assertEqual(result["recall"], 1.0)
        self.assertEqual(result["mrr"], 1.0)
        self.assertEqual(result["passed"], 2)

    def test_eval_flags_missing_expectation(self):
        data = json.loads(self.queries.read_text(encoding="utf-8"))
        data["queries"].append({"query": "nonexistent term", "expect": ["KB-9999"]})
        self.queries.write_text(json.dumps(data), encoding="utf-8")
        result = evaluate(self.vault, self.queries)
        self.assertFalse(result["ok"])
        self.assertEqual(result["passed"], 2)


class RetrievalSignalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self.vault = Vault.init(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_frontmatter_description_is_searchable(self):
        from agentmem.frontmatter import dump_frontmatter, split_frontmatter
        entry = self.vault.add_entry("skills", "Short title", "Body without the trigger words.",
                                     tags=[], source="s", today=TODAY)
        meta, body = split_frontmatter(entry.path.read_text(encoding="utf-8"))
        meta["name"] = "widget-helper"
        meta["description"] = "beta widget builder for release checks"
        entry.path.write_text(dump_frontmatter(meta, body), encoding="utf-8")
        hits = search(self.vault, "beta widget builder")
        self.assertEqual(hits[0].entry.id, entry.id)


class CjkAndInboxTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self.vault = Vault.init(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_single_cjk_character_query_matches(self):
        self.vault.add_entry("experience", "锁文件规则", "部署前检查锁文件。",
                             tags=["部署"], source="s", today=TODAY)
        hits = search(self.vault, "锁")
        self.assertEqual(hits[0].entry.title, "锁文件规则")

    def test_promote_ignores_stray_file_in_cwd(self):
        self.vault.capture("Inbox body", source="session", title="Real inbox item")
        stray_dir = Path(self.tmp.name) / "elsewhere"
        stray_dir.mkdir()
        (stray_dir / "INBOX-0001.md").write_text("wrong file", encoding="utf-8")
        old_cwd = os.getcwd()
        try:
            os.chdir(stray_dir)
            entry = self.vault.promote("INBOX-0001", to_library="experience")
        finally:
            os.chdir(old_cwd)
        self.assertEqual(entry.id, "EXP-0001")
        self.assertIn("Inbox body", entry.body)
        # The stray file in cwd is untouched.
        self.assertTrue((stray_dir / "INBOX-0001.md").is_file())


if __name__ == "__main__":
    unittest.main()

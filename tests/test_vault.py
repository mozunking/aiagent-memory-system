import tarfile
import tempfile
import unittest
from pathlib import Path

from agentmem.audit import audit
from agentmem.vault import ApprovalRequired, Vault, VaultError


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self.vault = Vault.init(self.root, assistant_name="Atlas", user_name="Demo")

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_creates_three_layers_eight_libraries(self):
        self.assertEqual(len(self.vault.libraries), 8)
        self.assertTrue((self.root / "discipline" / "AGENTS.md").is_file())
        self.assertTrue((self.root / "sediment" / "memory" / "MEMORY.md").is_file())
        self.assertTrue((self.root / "capability" / "skills" / "INDEX.md").is_file())
        self.assertEqual(audit(self.vault, strict=True).errors, [])

    def test_init_refuses_non_empty(self):
        with self.assertRaises(VaultError):
            Vault.init(self.root)

    def test_ids_increment_and_index_is_updated(self):
        e1 = self.vault.add_entry("experience", "First episode", "body", tags=["a"], source="s")
        e2 = self.vault.add_entry("experience", "Second episode", "body", tags=["b"], source="s")
        self.assertEqual(e1.id, "EXP-0001")
        self.assertEqual(e2.id, "EXP-0002")
        index = (self.root / "sediment" / "experience" / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("EXP-0001", index)
        self.assertIn("EXP-0002", index)

    def test_approval_boundary(self):
        with self.assertRaises(ApprovalRequired):
            self.vault.add_entry("knowledge", "Fact", "body", source="s")
        with self.assertRaises(ApprovalRequired):
            self.vault.add_entry("memory", "Preference", "body", source="s")
        e = self.vault.add_entry("knowledge", "Fact", "body", tags=["x"], source="s", approve=True)
        self.assertEqual(e.id, "KB-0001")
        entry_file = self.root / e.rel
        self.assertIn("status: active", entry_file.read_text(encoding="utf-8"))

    def test_discipline_direct_edit_only(self):
        with self.assertRaises(VaultError):
            self.vault.add_entry("discipline", "Rule", "body", source="s", approve=True)

    def test_ledger_is_append_only(self):
        self.vault.add_entry("experience", "One", "body", source="s")
        self.vault.add_entry("experience", "Two", "body", source="s")
        lines = (self.root / ".agentmem" / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertGreaterEqual(len(lines), 3)
        self.assertIn('"action": "add"', lines[1])

    def test_capture_and_promote(self):
        path = self.vault.capture("Deploy note\nCheck the cache key.", source="session", tags=["deploy"])
        self.assertTrue(path.is_file())
        entry = self.vault.promote("INBOX-0001", to_library="experience")
        self.assertEqual(entry.id, "EXP-0001")
        self.assertFalse(path.exists())
        self.assertEqual(entry.title, "Deploy note")
        self.assertTrue(audit(self.vault, strict=True).ok(strict=True))

    def test_promote_to_knowledge_needs_approval(self):
        self.vault.capture("Fact body", source="session")
        with self.assertRaises(ApprovalRequired):
            self.vault.promote("INBOX-0001", to_library="knowledge")
        entry = self.vault.promote("INBOX-0001", to_library="knowledge", approve=True)
        self.assertEqual(entry.library, "knowledge")

    def test_backup_roundtrip(self):
        self.vault.add_entry("experience", "Backup me", "important body", source="s")
        out = Path(self.tmp.name) / "backup.tar.gz"
        info = self.vault.backup(out)
        self.assertTrue(out.is_file())
        self.assertTrue((Path(str(out) + ".sha256")).is_file())
        self.assertEqual(len(info["sha256"]), 64)
        with tarfile.open(out, "r:gz") as tar:
            names = tar.getnames()
            self.assertIn("sediment/experience/EXP-0001-backup-me.md", names)
            self.assertIn(".agentmem/config.json", names)
            extracted = Path(self.tmp.name) / "restore"
            tar.extractall(extracted)
        self.assertEqual(Vault(extracted).iter_entries()[0].title, "Backup me")


if __name__ == "__main__":
    unittest.main()

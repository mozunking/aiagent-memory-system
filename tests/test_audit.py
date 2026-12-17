import datetime as dt
import tempfile
import unittest
from pathlib import Path

from agentmem.audit import audit
from agentmem.frontmatter import dump_frontmatter, split_frontmatter
from agentmem.vault import Vault

TODAY = dt.date(2026, 12, 17)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self.vault = Vault.init(self.root)
        self.kb = self.vault.add_entry(
            "knowledge", "Rule fact", "Verified body.", tags=["rule"], source="handbook",
            approve=True, today=TODAY)
        self.exp = self.vault.add_entry(
            "experience", "Rule incident", "What happened.", tags=["rule"], source="session",
            links=["KB-0001"], today=TODAY)

    def tearDown(self):
        self.tmp.cleanup()

    def _codes(self, report):
        return {(i.level, i.code) for i in report.issues}

    def test_clean_vault_passes_strict(self):
        report = audit(self.vault, today=TODAY, strict=True)
        self.assertTrue(report.ok(strict=True), report.format(strict=True))
        self.assertEqual(report.entries, 2)
        self.assertGreater(report.counts["discipline_lines"], 10)

    def test_budget_overflow_is_error(self):
        rule = self.root / "discipline" / "AGENTS.md"
        text = rule.read_text(encoding="utf-8")
        rule.write_text(text + "\n" * 200, encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "BUDGET_LINES"), self._codes(report))
        self.assertFalse(report.ok())

    def test_byte_budget_is_error(self):
        rule = self.root / "discipline" / "AGENTS.md"
        text = rule.read_text(encoding="utf-8").replace("byteBudget: 43000", "byteBudget: 100")
        rule.write_text(text, encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "BUDGET_BYTES"), self._codes(report))

    def test_resident_budget_is_error(self):
        mem = self.root / "sediment" / "memory" / "MEMORY.md"
        mem.write_text(mem.read_text(encoding="utf-8") + "\nextra\n" * 60, encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "RESIDENT_BUDGET"), self._codes(report))

    def test_missing_provenance_is_error(self):
        path = Path(self.kb.path)
        text = path.read_text(encoding="utf-8").replace("source: handbook\n", "")
        path.write_text(text, encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "MISSING_FIELD"), self._codes(report))

    def test_broken_links_are_errors(self):
        path = Path(self.exp.path)
        meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
        meta["links"] = ["KB-9999"]
        body += "\nSee [missing](nope.md).\n"
        path.write_text(dump_frontmatter(meta, body), encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        codes = self._codes(report)
        self.assertIn(("error", "BROKEN_LINK"), codes)
        self.assertIn(("error", "BROKEN_MDLINK"), codes)

    def test_unregistered_entry_is_error(self):
        idx = self.root / "sediment" / "experience" / "INDEX.md"
        idx.write_text("# Experience\n", encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "UNREGISTERED"), self._codes(report))

    def test_type_mismatch_is_error(self):
        path = Path(self.kb.path)
        text = path.read_text(encoding="utf-8").replace("type: semantic", "type: episodic")
        path.write_text(text, encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "TYPE_MISMATCH"), self._codes(report))

    def test_superseded_requires_replacement_and_valid_to(self):
        path = Path(self.kb.path)
        text = path.read_text(encoding="utf-8").replace("status: active", "status: superseded")
        path.write_text(text, encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "SUPERSEDED_MISSING"), self._codes(report))

    def test_stale_is_warning_and_strict_fails(self):
        report = audit(self.vault, today=TODAY + dt.timedelta(days=400), strict=True)
        self.assertIn(("warning", "STALE"), self._codes(report))
        self.assertFalse(report.ok(strict=True))
        self.assertTrue(audit(self.vault, today=TODAY + dt.timedelta(days=400)).ok())

    def test_secret_literal_is_error(self):
        path = Path(self.exp.path)
        text = path.read_text(encoding="utf-8")
        token = "gh" + "p_" + "A" * 24
        path.write_text(text + "\nstray token: " + token + "\n", encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "SECRET"), self._codes(report))

    def test_local_path_is_warning(self):
        path = Path(self.exp.path)
        text = path.read_text(encoding="utf-8")
        path.write_text(text + "\nmachine path: " + "/" + "root" + "/workspace/x\n", encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("warning", "LOCAL_PATH"), self._codes(report))

    def test_secret_in_inbox_capture_is_error(self):
        token = "gh" + "p_" + "B" * 24
        self.vault.capture("pasted note\ntoken: " + token, source="session")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "SECRET"), self._codes(report))

    def test_secret_in_resident_core_is_error(self):
        token = "gh" + "p_" + "C" * 24
        mem = self.root / "sediment" / "memory" / "MEMORY.md"
        mem.write_text(mem.read_text(encoding="utf-8") + "\n- leaked " + token + "\n", encoding="utf-8")
        report = audit(self.vault, today=TODAY)
        self.assertIn(("error", "SECRET"), self._codes(report))


if __name__ == "__main__":
    unittest.main()

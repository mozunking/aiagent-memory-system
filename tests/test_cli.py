import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from agentmem.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self._run(["init", str(self.root), "--assistant-name", "Atlas", "--user-name", "Demo"])

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_init_add_search_audit_flow(self):
        rc, out, _ = self._run(["-C", str(self.root), "add", "experience", "--title", "Deploy lesson",
                                "--body", "Run the smoke test before deploying.", "--tags", "deploy",
                                "--source", "session"])
        self.assertEqual(rc, 0)
        self.assertIn("EXP-0001", out)
        rc, out, _ = self._run(["-C", str(self.root), "search", "deploy smoke", "--explain"])
        self.assertEqual(rc, 0)
        self.assertIn("Deploy lesson", out)
        rc, out, _ = self._run(["-C", str(self.root), "audit", "--strict", "--json"])
        self.assertEqual(rc, 0)
        self.assertTrue(json.loads(out)["ok"])

    def test_approval_gate_exit_code(self):
        rc, _, err = self._run(["-C", str(self.root), "add", "knowledge", "--title", "Fact",
                                "--body", "body", "--source", "s"])
        self.assertEqual(rc, 2)
        self.assertIn("approval required", err)
        rc, _, _ = self._run(["-C", str(self.root), "add", "knowledge", "--title", "Fact",
                              "--body", "body", "--source", "s", "--approve"])
        self.assertEqual(rc, 0)

    def test_capture_promote_and_graph_json(self):
        rc, out, _ = self._run(["-C", str(self.root), "capture", "--text", "Quick note\nDetails",
                                "--source", "session"])
        self.assertEqual(rc, 0)
        rc, out, _ = self._run(["-C", str(self.root), "promote", "INBOX-0001", "--to", "projects"])
        self.assertEqual(rc, 0)
        self.assertIn("PRJ-0001", out)
        rc, out, _ = self._run(["-C", str(self.root), "graph", "--format", "json"])
        self.assertEqual(rc, 0)
        graph = json.loads(out)
        self.assertEqual(len(graph["nodes"]), 5)  # 4 resident files + 1 entry

    def test_stats_and_backup(self):
        out_file = Path(self.tmp.name) / "b.tar.gz"
        rc, out, _ = self._run(["-C", str(self.root), "backup", "--out", str(out_file)])
        self.assertEqual(rc, 0)
        self.assertTrue(out_file.is_file())
        rc, out, _ = self._run(["-C", str(self.root), "stats", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["libraries"], 8)

    def test_supersede_eval_and_verify_cli(self):
        rc, out, _ = self._run(["-C", str(self.root), "add", "knowledge", "--title", "Old fact",
                                "--body", "body v1", "--source", "s", "--approve"])
        self.assertEqual(rc, 0)
        rc, out, _ = self._run(["-C", str(self.root), "supersede", "KB-0001",
                                "--title", "New fact", "--body", "body v2",
                                "--source", "s", "--approve"])
        self.assertEqual(rc, 0)
        self.assertIn("KB-0002", out)
        queries = Path(self.tmp.name) / "q.json"
        queries.write_text(json.dumps({"k": 3, "queries": [
            {"query": "new fact", "expect": ["KB-0002"]}]}), encoding="utf-8")
        rc, out, _ = self._run(["-C", str(self.root), "eval", str(queries)])
        self.assertEqual(rc, 0)
        self.assertIn("1/1 queries passed", out)
        backup = Path(self.tmp.name) / "v.tar.gz"
        rc, _, _ = self._run(["-C", str(self.root), "backup", "--out", str(backup)])
        self.assertEqual(rc, 0)
        rc, out, _ = self._run(["verify", str(backup)])
        self.assertEqual(rc, 0)
        self.assertIn("verify: OK", out)

    def test_unknown_library_returns_2(self):
        rc, _, err = self._run(["-C", str(self.root), "add", "nope", "--title", "x", "--body", "y"])
        self.assertEqual(rc, 2)
        self.assertIn("unknown library", err)

    def test_missing_input_file_returns_2_without_traceback(self):
        missing = str(Path(self.tmp.name) / "does-not-exist.md")
        rc, _, err = self._run(["-C", str(self.root), "add", "experience", "--title", "T",
                                "--body-file", missing])
        self.assertEqual(rc, 2)
        self.assertIn("error: cannot read --body-file", err)
        rc, _, err = self._run(["-C", str(self.root), "capture", "--text-file", missing])
        self.assertEqual(rc, 2)
        self.assertIn("error: cannot read --text-file", err)

    def test_unwritable_graph_output_returns_2(self):
        target = Path(self.tmp.name) / "no-such-dir" / "graph.mmd"
        rc, _, err = self._run(["-C", str(self.root), "graph", "--out", str(target)])
        self.assertEqual(rc, 2)
        self.assertIn("error: cannot write", err)


if __name__ == "__main__":
    unittest.main()

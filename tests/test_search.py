import tempfile
import unittest
from pathlib import Path

from agentmem.graph import build_graph, to_dot, to_json, to_mermaid
from agentmem.search import search, tokenize
from agentmem.vault import Vault


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "vault"
        self.vault = Vault.init(self.root)
        self.kb = self.vault.add_entry(
            "knowledge", "Cache key must include lockfile hash",
            "Use hashFiles in the CI cache key to avoid stale dependencies.",
            tags=["ci", "cache"], source="handbook", approve=True)
        self.exp = self.vault.add_entry(
            "experience", "Stale dependency restored by CI",
            "The cache missed the lockfile change. Fixed by linking to KB-0001.",
            tags=["ci"], source="session", links=["KB-0001"])

    def tearDown(self):
        self.tmp.cleanup()

    def test_tokenize_handles_cjk_bigrams(self):
        self.assertIn("部署", tokenize("部署检查"))
        self.assertIn("ci", tokenize("CI cache"))

    def test_title_and_tag_boost(self):
        hits = search(self.vault, "cache lockfile")
        self.assertEqual(hits[0].entry.id, "KB-0001")

    def test_cjk_query(self):
        self.vault.add_entry("experience", "双闸规则", "发布前核对行数预算与字节预算。",
                             tags=["部署", "预算"], source="session")
        hits = search(self.vault, "部署预算")
        self.assertEqual(hits[0].entry.title, "双闸规则")

    def test_graph_expansion_adds_linked_entry(self):
        hits = search(self.vault, "stale dependency")
        ids = [h.entry.id for h in hits]
        self.assertIn("EXP-0001", ids)
        self.assertIn("KB-0001", ids)
        kb_hit = [h for h in hits if h.entry.id == "KB-0001"][0]
        self.assertTrue(any(reason.startswith("graph<-") for reason in kb_hit.reasons))

    def test_status_filter(self):
        e = self.vault.add_entry("experience", "Old deploy note", "old deploy procedure",
                                 tags=["deploy"], source="s")
        path = Path(e.path)
        text = path.read_text(encoding="utf-8").replace("status: active", "status: archived")
        path.write_text(text, encoding="utf-8")
        active = search(self.vault, "deploy")
        self.assertNotIn("EXP-0002", [h.entry.id for h in active])
        all_hits = search(self.vault, "deploy", include_all=True)
        self.assertIn("EXP-0002", [h.entry.id for h in all_hits])

    def test_graph_exports(self):
        graph = build_graph(self.vault)
        self.assertTrue(any(e["source"] == "EXP-0001" and e["target"] == "KB-0001"
                            for e in graph["edges"]))
        self.assertIn("KB_0001", to_mermaid(graph))
        self.assertIn('"EXP-0001" -> "KB-0001"', to_dot(graph))
        self.assertIn('"nodes"', to_json(graph))


if __name__ == "__main__":
    unittest.main()

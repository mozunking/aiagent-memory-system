import unittest

from agentmem.frontmatter import dump_frontmatter, parse_yaml_subset, split_frontmatter


class FrontmatterTests(unittest.TestCase):
    def test_inline_and_block_lists(self):
        meta = parse_yaml_subset("tags: [a, b, c]\nlinks:\n  - KB-0001\n  - EXP-0002\n")
        self.assertEqual(meta["tags"], ["a", "b", "c"])
        self.assertEqual(meta["links"], ["KB-0001", "EXP-0002"])

    def test_scalars(self):
        meta = parse_yaml_subset('title: "hello: world"\ncount: 3\nok: true\nempty: null\n')
        self.assertEqual(meta["title"], "hello: world")
        self.assertEqual(meta["count"], 3)
        self.assertIs(meta["ok"], True)
        self.assertIsNone(meta["empty"])

    def test_roundtrip_preserves_special_values(self):
        meta = {
            "id": "KB-0001",
            "title": "Cache key: include the lockfile",
            "tags": ["ci", "cache"],
            "created": "2026-12-17",
            "links": ["EXP-0001"],
        }
        text = dump_frontmatter(meta, "Body line")
        parsed, body = split_frontmatter(text)
        self.assertEqual(parsed["title"], meta["title"])
        self.assertEqual(parsed["tags"], meta["tags"])
        self.assertEqual(parsed["links"], ["EXP-0001"])
        self.assertEqual(body.strip(), "Body line")

    def test_missing_frontmatter(self):
        meta, body = split_frontmatter("just text")
        self.assertEqual(meta, {})
        self.assertEqual(body, "just text")

    def test_roundtrip_restores_escaped_quotes(self):
        for title in ['He said "x: y"', '"quoted"', 'a: b "c"']:
            text = dump_frontmatter({"title": title}, "Body")
            parsed, _ = split_frontmatter(text)
            self.assertEqual(parsed["title"], title, text)

    def test_roundtrip_list_items_with_commas_and_brackets(self):
        tags = ["a, b", "ci", "x[y]", "plain"]
        text = dump_frontmatter({"tags": tags}, "Body")
        parsed, _ = split_frontmatter(text)
        self.assertEqual(parsed["tags"], tags, text)

    def test_inline_list_keeps_quoted_commas(self):
        meta = parse_yaml_subset('tags: ["a, b", c, \'d, e\']\n')
        self.assertEqual(meta["tags"], ["a, b", "c", "d, e"])


if __name__ == "__main__":
    unittest.main()

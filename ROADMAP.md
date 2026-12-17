# Roadmap

## v0.1 (current)
- 3L8L vault layout, governed writes, hybrid recall, audit gates, graph export, backup.
- Example vault and CI with clean-pass + seeded-failure tests.

## v0.2 (current)
- **Done:** `agentmem supersede OLD ...` sets `valid_to` and `superseded_by` atomically.
- **Done:** `agentmem verify` checks sha256 sidecar, safe tar members and vault structure.
- **Done:** `agentmem eval queries.json` runs recall@k / MRR regression sets; example and CI included.
- **Done:** CJK unigram + bigram tokenization, so single-character queries match.
- Optional export adapters (JSONL) for interoperability with external memory stores.
- Pluggable tokenizers while keeping the stdlib-only default.
- Signed backups beyond sha256 (detached signatures).

## v0.3 (current)
- **Done:** frontmatter name/description + path indexing, title/tag coverage boost (local MRR 0.792 → 0.806).
- Public synthetic benchmark with more queries and difficulty levels (no invented numbers).
- Optional embedding backend behind an extra; default remains lexical + graph.
- MCP server exposing `search`, `capture`, `promote` with approval gates.

## Explicit non-goals
- No hosted service or telemetry.
- No automatic promotion into knowledge or discipline.
- No auto-published Pages site; releases are explicit tags.
- No silent rewriting of history: supersession preserves the old entry.

Ideas and corrections are welcome in Discussions or Issues.

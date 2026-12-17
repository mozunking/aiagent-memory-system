# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.3.2] - 2026-12-17

### Added
- Optional conservative query synonym expansion (`search --expand`), off by default;
  deterministic `expand_query()` and one unit test (51 tests total).

### Changed
- Example evaluation set expanded from 22 to 24 queries
  (recall@5 = 1.000, MRR = 0.979 on the example vault).

## [0.3.1] - 2026-12-17

### Changed
- Expanded the bundled example evaluation set from 9 to 22 queries
  (recall@5 = 1.000, MRR = 0.977 on the example vault); CI uses it as a regression gate.

## [0.3.0] - 2026-12-17

### Added
- Frontmatter `name` and `description` are now indexed at x2 weight (skills and role cards
  become findable by their trigger text).
- Relative path tokens are indexed; title/tag coverage nudges ranking after BM25
  (`1 + 0.45*title_cov + 0.15*tag_cov`).
- Regression test for frontmatter description recall (50 tests total).

### Performance note
- Local 12-query eval: recall@5 stays 1.000, MRR improves 0.792 → 0.806 after the new
  signals (same query set; deterministic, offline).

## [0.2.0] - 2026-12-17

### Added
- `agentmem supersede OLD ...`: atomically create a replacement and mark the old entry
  `superseded` with `valid_to` + `superseded_by` (approval gates preserved).
- `agentmem verify backup.tar.gz`: verify sidecar sha256, reject unsafe tar members,
  and re-open the extracted vault to count entries.
- `agentmem eval queries.json`: recall@k / MRR evaluation with per-query pass/fail;
  bundled 9-query example set and CI step.
- Secret scanner now also flags email addresses, Chinese mobile numbers and private IPs.

### Changed
- CJK tokenization now indexes characters **and** bigrams, fixing single-character
  CJK queries.
- `promote` resolves inbox names against the vault inbox first, not the process cwd.
- Docs, roadmap, README badges and contributing guide updated for v0.2.0.

## [0.1.0] - 2026-12-17

### Added
- 3L8L vault layout: three layers (discipline, sediment, capability) and eight libraries
  (discipline, knowledge, memory, experience, projects, experts, skills, plugins).
- `agentmem` CLI with `init`, `add`, `capture`, `promote`, `search`, `audit`, `graph`,
  `list`, `stats`, `backup`, `doctor`.
- Governed writes: approval gate for knowledge/memory/discipline; append-only ledger.
- Hybrid recall: field-weighted BM25, CJK bigram tokenization, recency/confidence nudges,
  1-hop graph expansion, explain output.
- Mechanical audit: line/byte budgets, resident memory budget, required provenance,
  index registration, link checks, supersession rules, staleness warnings, secret and
  local-path scan.
- Example vault (`examples/vault`) with 9 entries, including a superseded fact.
- Bilingual README (English / 简体中文), three SVG diagrams, docs, community files,
  GitHub Actions CI and a tag-triggered release workflow.

[0.3.2]: https://github.com/mozunking/aiagent-memory-system/releases/tag/v0.3.2
[0.3.1]: https://github.com/mozunking/aiagent-memory-system/releases/tag/v0.3.1
[0.3.0]: https://github.com/mozunking/aiagent-memory-system/releases/tag/v0.3.0
[0.2.0]: https://github.com/mozunking/aiagent-memory-system/releases/tag/v0.2.0
[0.1.0]: https://github.com/mozunking/aiagent-memory-system/releases/tag/v0.1.0

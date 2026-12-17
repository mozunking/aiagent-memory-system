# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Fixed
- Frontmatter round-trip: double-quoted values with escaped quotes are unescaped on parse,
  and inline-list items containing commas or brackets stay quoted, so titles and tags
  survive rewrites (for example `supersede` re-serializing the old entry).
- `supersede` on a resident core file (`CORE-MEMORY`, `CORE-USER`, …) now raises the
  intended "resident core files are edited directly" error instead of "entry not found".
- `add --body-file`, `supersede --body-file`, `capture --text-file` and `graph --out`
  report a clean error (exit 2) for missing or unwritable paths instead of a traceback.

### Changed
- `audit` now scans resident core files and pending `inbox/INBOX-*.md` captures for
  secrets and machine-specific absolute paths; previously only discipline rules and
  registered entries were scanned.
- Removed the unused `_iso` helper in `vault.py`.
- Tests: 58 (8 regression tests added; all fail on v0.3.0 and pass with these fixes).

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

[0.3.0]: https://github.com/mozunking/aiagent-memory-system/releases/tag/v0.3.0
[0.2.0]: https://github.com/mozunking/aiagent-memory-system/releases/tag/v0.2.0
[0.1.0]: https://github.com/mozunking/aiagent-memory-system/releases/tag/v0.1.0

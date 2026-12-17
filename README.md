<p align="center">
  <img src="assets/banner.svg" alt="Agent Memory System: three layers, eight libraries, governed writes, hybrid recall" width="100%">
</p>

# Agent Memory System (3L8L)

[![CI](https://github.com/mozunking/aiagent-memory-system/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mozunking/aiagent-memory-system/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](pyproject.toml)
[![Version 0.3.0](https://img.shields.io/badge/version-0.3.0-blue.svg)](CHANGELOG.md)
[![Docs: CC BY 4.0](https://img.shields.io/badge/docs-CC_BY_4.0-blue.svg)](https://creativecommons.org/licenses/by/4.0/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**English** | [简体中文](README.zh-CN.md)

**A local-first, auditable memory system for AI agents: three layers, eight libraries, governed writes, hybrid recall.**

Most memory projects answer *where do I store things*. 3L8L also answers *what is allowed to
change, who may change it, and how do we prove the checks still work*. It is plain Markdown,
a small JSON config, an append-only ledger, and a dependency-free Python CLI.

```bash
agentmem init ./my-memory
agentmem search "cache lockfile" --explain
agentmem audit --strict
```

## Why this exists

Your agent is good on Monday and forgets the rules on Tuesday. Adding a bigger context
window helps, but it does not solve **memory governance**:

- A guess becomes a "fact" and is repeated with confidence.
- A stale preference survives because nobody records when it was last verified.
- Rules grow to 800 lines; "keep it short" is advice, not a check.
- A checker writes its own evidence, so a green result means nothing.
- Auto-summaries delete the failed approaches first — the part that prevents repeats.

3L8L makes the write boundary and the audit gates executable. Retrieval is deterministic
and offline by default; the design borrows proven mechanisms from high-star memory projects
(see [landscape](docs/05-landscape.md)) without requiring a vector database or an API key.

<p align="center">
  <img src="assets/architecture.svg" alt="Three layers and eight libraries with governance gates" width="96%">
</p>

## What makes it different

| Dimension | 3L8L |
|---|---|
| **Write boundary** | Agent appends `experience`/`projects`; `knowledge`, `memory` and rules need human approval |
| **Temporal facts** | Facts are superseded with `valid_to` + `superseded_by`; history is never overwritten |
| **Hard budgets** | `AGENTS.md` <= 147 lines / 43 KB, `MEMORY.md` <= 48 lines, enforced by `audit` and CI |
| **Mechanical gates** | Missing provenance, broken links, unregistered entries, wrong types, stale facts, secrets |
| **Hybrid recall** | Field-weighted BM25 + CJK character bigrams + recency/confidence + 1-hop graph expansion |
| **Explainable hits** | Every result shows matched terms and graph sources; `--json` for agent integration |
| **Local-first** | Markdown vault + stdlib Python; no network calls, no telemetry, no hosted dependency |
| **Tested checks** | CI passes on a clean vault **and** proves seeded violations fail (`scripts/smoke.sh`) |

## Quickstart

Requires Python 3.10+ and nothing else.

```bash
git clone https://github.com/mozunking/aiagent-memory-system.git
cd aiagent-memory-system
python3 -m pip install -e .

agentmem init ./my-memory --assistant-name "Atlas" --user-name "You"
cd my-memory

# Fast capture (no schema debate)
agentmem capture --text "Release checklist: audit, smoke, tag." --source session
agentmem promote INBOX-0001 --to experience

# Governed write: knowledge needs explicit approval
agentmem add knowledge --title "Cache key rule" \
  --body "Include the lockfile hash in the CI cache key." \
  --tags ci --source handbook --approve

# Recall with explanations, then run the gates
agentmem search "cache key" --explain
agentmem audit --strict
```

No install? Run from the repo with `PYTHONPATH=. python3 -m agentmem ...`.

### Try the bundled example

```console
$ agentmem -C examples/vault audit --strict
Audit: 9 entries · 0 error(s) · 0 warning(s) · PASS (strict)

$ agentmem -C examples/vault search "cache lockfile" --explain
1. [KB-0002] 6.297  CI cache key includes lockfile hash
   sediment/knowledge/KB-0002-ci-cache-key-includes-lockfile-hash.md
   bm25:cache,lockfile | graph<-EXP-0001,SKL-0001
   Current rule: hash the lockfile in the cache key.
2. [EXP-0001] 3.694  Cache miss after dependency bump
   sediment/experience/EXP-0001-cache-miss-after-dependency-bump.md
   bm25:cache | graph<-KB-0002
   Stale dependency tree restored because the cache key ignored the lockfile.
```

The example includes a superseded fact (`KB-0001`) linked to its replacement (`KB-0002`).
Default search hides it; `search --all` still returns the history.

## The model: three layers, eight libraries

| Layer | Library | Memory kind | Write policy | What belongs there |
|---|---|---|---|---|
| Discipline | `discipline` | rules | human, in `AGENTS.md` | hard constraints, budgets, changelog |
| Sediment | `knowledge` | semantic | human approval | verified facts, values, versions |
| Sediment | `memory` | profile + resident | human approval | identity, user preferences, core `MEMORY.md` |
| Sediment | `experience` | episodic | agent appends | dated events, failures, decisions |
| Sediment | `projects` | working | agent appends | goals, state, open loops |
| Capability | `experts` | persona | draft | role cards for specialists |
| Capability | `skills` | procedural | draft | replayable procedures, checklists |
| Capability | `plugins` | tool record | record after audit | external tools, versions, licenses |

Read [docs/01-architecture.md](docs/01-architecture.md) for the layout and
[docs/04-memory-types.md](docs/04-memory-types.md) for the taxonomy that maps cognitive
mechanisms (working, episodic, semantic, procedural) to libraries.

<p align="center">
  <img src="assets/lifecycle.svg" alt="Memory lifecycle: capture, triage, governed write, link, recall, audit, distill" width="96%">
</p>

## What we learned from high-star projects

We studied the public designs below on 2026-12-17 (live star counts in
[docs/05-landscape.md](docs/05-landscape.md)). Ideas were adapted; no code was copied.

| Project | Mechanism studied | What 3L8L adopts |
|---|---|---|
| [mem0](https://github.com/mem0ai/mem0) | ADD-only accumulation, multi-signal retrieval, temporal reasoning | append-based memory, BM25 + tags + title + graph signals, dated facts |
| [Graphiti / Zep](https://github.com/getzep/graphiti) | Bi-temporal context graph, invalidate instead of delete, episodes as provenance | `valid_from/valid_to`, `superseded_by`, `source` on every entry |
| [Cognee](https://github.com/topoteretes/cognee) | Session memory vs permanent memory; remember/recall/improve/forget | `inbox/` capture, explicit `promote`, audit + backup loop |
| [MemOS](https://github.com/MemTensor/MemOS) | Unified store/retrieve/manage API, memory cubes, feedback | one CLI, per-library namespaces, append-only ledger |
| [A-MEM](https://github.com/agiresearch/A-mem) | Zettelkasten attributes, automatic links, memory evolution | structured frontmatter, `links`, graph-aware recall |
| [HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) | Associative multi-hop graph retrieval | 1-hop graph bonus + graph export |
| [LangMem](https://github.com/langchain-ai/langmem) | Semantic/episodic/procedural memory; hot-path tools + background manager | memory-type mapping; cheap capture, explicit consolidation |
| [Letta / MemGPT](https://github.com/letta-ai/letta) | Tiered memory: resident core + archival memory | `MEMORY.md` core (<= 48 lines) + eight searchable libraries |
| [GraphRAG](https://github.com/microsoft/graphrag) | Entity/relationship graph and community summaries | link graph and hub degree visibility |
| [anthropics/skills](https://github.com/anthropics/skills) | Skills as folders with `SKILL.md` | procedural library format |

The differentiator is not a new similarity function. It is the **enforced governance
layer**: hard budgets, human promotion gates, supersession, ledgers, audits, and tests that
prove the gates can fail. See [docs/02-write-governance.md](docs/02-write-governance.md).

<p align="center">
  <img src="assets/recall.svg" alt="Hybrid recall pipeline" width="96%">
</p>

## CLI at a glance

| Command | Purpose |
|---|---|
| `agentmem init <dir>` | create the 3L8L layout: indexes, rule file, resident core, config |
| `agentmem capture` / `promote` | fast inbox capture, then governed promotion |
| `agentmem add <library>` | governed write (`--approve` for knowledge/memory) |
| `agentmem search "<query>" [-k N] [--lib L] [--all] [--json] [--explain]` | hybrid recall |
| `agentmem supersede OLD ...` | create a replacement, mark the old entry superseded with `valid_to` |
| `agentmem eval queries.json` | recall@k / MRR regression set with per-query pass/fail |
| `agentmem verify backup.tar.gz` | check sha256 sidecar, safe tar members and vault structure |
| `agentmem audit [--strict] [--json]` | budgets, schema, links, indexes, secrets, staleness |
| `agentmem graph [--format mermaid\|dot\|json]` | export the memory link graph |
| `agentmem stats` / `list` | inspect counts and entries |
| `agentmem backup --out file.tar.gz` | verifiable backup with sha256 |
| `agentmem doctor` | quick health summary |

## What the audit checks

- **Budgets**: `discipline/AGENTS.md` line and byte budget; `MEMORY.md` line budget.
- **Provenance**: required `source`, `created`, `last_verified`, `confidence`, `valid_from`.
- **Schema**: type matches library, IDs unique and matching filenames, valid dates.
- **History**: superseded entries carry `valid_to` and a resolvable `superseded_by`.
- **Links & indexes**: frontmatter links, Markdown links, and `INDEX.md` registration.
- **Hygiene**: credential-shaped strings (error), stale `last_verified` (warning),
  machine-specific absolute paths (warning). Scanned across rules, entries, resident core
  files and pending inbox captures.

Run `agentmem audit --strict` to make warnings fail the build. CI also runs the suite on a
clean example vault and on seeded failures.

## Documentation map

| Document | Read it when |
|---|---|
| [Architecture](docs/01-architecture.md) | you want the layout and the design rationale |
| [Write governance](docs/02-write-governance.md) | you are adding a library, rule or gate |
| [Hybrid recall](docs/03-recall.md) | you need to tune search, read scores or run the eval set |
| [Memory types](docs/04-memory-types.md) | you are unsure where an entry belongs |
| [Landscape](docs/05-landscape.md) | you want the dated study of high-star memory projects |
| [Worked example](docs/06-example.md) | you want to see real command output |
| [Roadmap](ROADMAP.md) | you want to contribute or see non-goals |
| [Attribution](ATTRIBUTION.md) | you want to know what was borrowed |

## Who it is for

- Developers running long-lived agents who are tired of re-teaching the same rules.
- Teams whose `AGENTS.md` / `CLAUDE.md` keeps growing and needs a hard budget.
- Anyone who needs an audit trail for "why does the agent believe this?".
- Researchers who want a small, reproducible memory baseline without a vector DB.

**Not for**: people who want a turnkey hosted vector memory service — use
[mem0](https://github.com/mem0ai/mem0) or [Graphiti](https://github.com/getzep/graphiti).
3L8L is the governance and offline-recall layer you can put beside them.

## Verification honesty

- Tests: 58 unit tests, stable on Python 3.10–3.13 (CI matrix).
- No cross-system accuracy benchmark is claimed. The bundled example ships a deterministic
  9-query evaluation set (recall@5 = 1.000, MRR = 1.000) that CI runs as a regression gate.
- Retrieval is lexical + graph in v0.1; embeddings and a benchmark harness are on the
  [roadmap](ROADMAP.md).

## Contributing and license

Issues and PRs are welcome — read [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md). Security reports follow [SECURITY.md](SECURITY.md).

Code is licensed under [MIT](LICENSE); documentation is CC BY 4.0.
If this project saves you time, a star helps others find it.

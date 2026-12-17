# Landscape: what high-star agent-memory projects do

Snapshot date: **2026-12-17**. Stars and license fields were read from the GitHub REST API
for each repository; counts move daily and are included for orientation, not ranking.
We read each project's README and public design description. **We did not run their
benchmarks and we did not copy their code.** For the mapping into this repository, see
[`ATTRIBUTION.md`](../ATTRIBUTION.md).

## Snapshot

| Repository | Stars | License | Primary idea |
|---|---:|---|---|
| [openclaw/openclaw](https://github.com/openclaw/openclaw) | 396,336 | MIT | Local-first assistant control plane, channels, skills, security |
| [anthropics/skills](https://github.com/anthropics/skills) | 208,825 | mixed (many Apache-2.0) | Skills as folders with `SKILL.md` |
| [mem0ai/mem0](https://github.com/mem0ai/mem0) | 70,603 | Apache-2.0 | Memory layer: ADD-only extraction, multi-signal retrieval, temporal reasoning |
| [microsoft/graphrag](https://github.com/microsoft/graphrag) | 37,120 | MIT | Batch graph extraction + community summaries for RAG (maintenance mode) |
| [topoteretes/cognee](https://github.com/topoteretes/cognee) | 34,047 | Apache-2.0 | Memory pipelines: remember, recall, improve, forget; session to permanent |
| [getzep/graphiti](https://github.com/getzep/graphiti) | 33,624 | Apache-2.0 | Temporal context graph: entities, valid-window facts, episodes |
| [letta-ai/letta](https://github.com/letta-ai/letta) | 25,751 | Apache-2.0 | Stateful agents with tiered memory (MemGPT lineage) |
| [MemTensor/MemOS](https://github.com/MemTensor/MemOS) | 12,660 | Apache-2.0 | Memory operating system: MemCubes, unified API, feedback/correction |
| [OSU-NLP-Group/HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) | 4,193 | MIT | Associative graph retrieval for multi-hop long-term memory |
| [langchain-ai/langmem](https://github.com/langchain-ai/langmem) | 1,823 | MIT | Semantic/episodic/procedural memory; hot-path tools + background manager |
| [agiresearch/A-mem](https://github.com/agiresearch/A-mem) | 1,243 | MIT | Zettelkasten-style notes with automatic linking and evolution |
| [AgentMemoryWorld/Awesome-Agent-Memory](https://github.com/AgentMemoryWorld/Awesome-Agent-Memory) | 257 | none declared | Survey taxonomy: substrate, cognitive mechanism, subject |
| [mozunking/aiagent-harness-engineering](https://github.com/mozunking/aiagent-harness-engineering) | companion | MIT | Write boundary, hard budgets, auditable rules |

Star counts move. Re-run the GitHub API if you need current values.

## Notes per project

### mem0 (70.6k)

The README describes a 2026 memory algorithm built around **single-pass ADD-only
extraction**: memories accumulate rather than being rewritten. Retrieval fuses **semantic,
BM25 keyword and entity matching**, with **temporal reasoning** to pick the right dated
instance, and **entity linking** across memories. The managed platform reports LoCoMo 92.5
and LongMemEval 94.4; the README notes the open-source SDK should expect directionally
similar but not identical gains.

**Adopted:** ADD-only accumulation, multi-signal retrieval, time-aware ranking, explicit
entities through tags/links. **Not adopted:** hosted pipeline and LLM extraction, which
need network and API keys; entity extraction is manual tags/links in v0.1.

### Graphiti / Zep (33.6k)

A **context graph** stores entities, relationship/fact edges with validity windows, raw
**episodes** as provenance, and an optional ontology. Facts are invalidated, not deleted;
hybrid retrieval combines semantic, keyword and graph traversal; ingestion is incremental.

**Adopted:** `status: superseded`, `superseded_by`, `valid_to`, `source` on every entry,
links as a graph, default-active vs historical recall. **Not adopted:** graph database and
LLM-driven entity extraction for v0.1.

### Cognee (34.0k)

Presents a lifecycle of **remember -> recall -> improve -> forget**, with fast **session
memory** and a distillation step when a session ends. Ingestion turns content into
entities, relationships and chunks; retrieval picks a strategy per question.

**Adopted:** `inbox/` as session capture, explicit promotion to permanent libraries,
audit as a first-class operation. **Not adopted:** heavy ingestion pipeline and ontology
editor; those need Python dependencies and an LLM.

### MemOS (12.7k)

Frames memory as an **operating system** with a unified store/retrieve/manage API,
**MemCubes** for isolation/sharing, feedback and correction, and asynchronous ingestion.
It supports text, images, tool traces and personas in one system.

**Adopted:** one CLI namespace for all memory operations, per-library namespaces, a ledger
for correction history. **Not adopted:** multi-modal memory and hosted service.

### Letta / MemGPT (25.8k)

Builds stateful agents with memory that persists across sessions. The MemGPT lineage is
known for tiered memory: a small core that stays in context and archival memory retrieved
on demand. The repository notes active development moved to `letta-ai/letta-code`.

**Adopted:** resident core (`MEMORY.md`, 48 lines) plus archival libraries. **Not adopted:**
agent runtime, since this project is the memory layer an agent calls.

### HippoRAG (4.2k)

A memory framework that emphasizes **associativity** (multi-hop retrieval) and
sense-making over graph-structured knowledge, aimed at being cheaper than batch graph RAG
pipelines. v0.1 borrows the associative idea only.

**Adopted:** one-hop link expansion during recall, graph export, explicit links between
episodes and facts. **Not adopted:** offline graph indexing with embedding models; that is
future work.

### LangMem (1.8k)

Functional memory primitives usable with any storage, **hot-path tools** for agents to
record/search during conversation, and a **background memory manager** that extracts,
consolidates and updates knowledge. Also distinguishes semantic, episodic and procedural
memory and supports prompt optimization.

**Adopted:** memory-type mapping, capture vs promotion, "hot path is cheap; consolidation
is explicit". **Not adopted:** LLM prompt optimization; out of scope for a deterministic
core.

### GraphRAG (37.1k)

Microsoft's research pipeline extracts entities/relationships and community summaries for
question answering over private text. Its README now says the project is largely in
maintenance mode and not accepting new feature PRs. Graphiti's comparison calls GraphRAG
batch-oriented and suited to static document summarization.

**Adopted:** the value of graph structure and hub visibility; `graph` export includes
degree counts. **Not adopted:** batch community summarization; too heavy for a local
memory vault.

### A-MEM (1.2k)

An agentic memory system inspired by **Zettelkasten**: new memories become structured
notes with attributes, tags and contextual descriptions; related notes are linked;
memory "evolves" as connections update metadata and context.

**Adopted:** structured frontmatter, links, and graph-aware recall. **Not adopted:** LLM
auto-generation of tags and automatic rewriting of old notes (we prefer explicit
supersession).

### Awesome-Agent-Memory (257)

A survey and paper list (TMLR 2026) organizing foundation-agent memory along **substrate**
(internal/external), **cognitive mechanism** (sensory, working, episodic, semantic,
procedural) and **subject** (user-centric/agent-centric). It reports 1,224 papers in the
list as of 2026-07-22.

**Adopted:** the taxonomy used in [04-memory-types.md](04-memory-types.md), plus the
reminder that evaluation must cover evolving, user-dependent environments.

### anthropics/skills (208.8k)

Skills are folders of instructions, scripts and resources loaded dynamically; a minimal
skill is a `SKILL.md` with `name` and `description` frontmatter. The repo is a reference
for skill structure and progressive disclosure.

**Adopted:** procedural memory library and compact skill entries. **Not adopted:** the
full skill runtime; integration is left to the host agent.

### OpenClaw (396.3k)

A local-first assistant control plane (gateway) for sessions, tools, channels and nodes,
with skills, plugins, pairing and a security guide. It treats inbound messages as
untrusted input.

**Adopted:** local-first posture, security-minded defaults, skills as an extension unit.
**Not adopted:** channels and runtime; separate concern.

### Agent Harness Playbook (companion)

The sibling repository argues for a human-controlled write boundary between experience and
knowledge/procedure/discipline, with hard line budgets enforced by CI, and notes that
checks must be tested with seeded failures. 3L8L implements those ideas as an executable
CLI and adds a retrieval layer.

## What is genuinely different here

Storage layers are a solved commodity: vectors, graphs and Markdown are all well covered
by the projects above. The rarer property is an **enforced governance layer for agent
memory**: independent rule library with hard line/byte budgets, human approval before
promotion into knowledge or rules, append-only ledgers, supersession instead of silent
overwrite, index registration, secret/staleness audits, and CI tests proving the gates can
fail. This repository focuses on that gap while keeping a useful offline recall engine.

## Explicit non-goals

- Replacing mem0/Zep/Graphiti as a production-scale vector or graph store.
- Claiming benchmark numbers we did not reproduce.
- Autonomous rewriting of facts or rules by an LLM.
- Network calls, telemetry or hosted services in the default path.

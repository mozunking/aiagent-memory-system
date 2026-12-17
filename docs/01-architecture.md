# Architecture

![3L8L architecture](../assets/architecture.svg)

3L8L separates **what an agent may remember** from **what it is allowed to change**.
The vault is plain Markdown plus a tiny JSON config and an append-only JSONL ledger.
Every gate is a local, deterministic command, so it can run in CI, on a laptop, or on a
phone without an API key.

## Three layers, eight libraries

| Layer | Library | Memory kind | Default write policy | Example entry |
|---|---|---|---|---|
| Discipline | `discipline` | rules and budgets | human only, in `AGENTS.md` | a 147-line rule budget |
| Sediment | `knowledge` | semantic | human approval (`--approve`) | "Node 20 is the supported runtime" |
| Sediment | `memory` | profile + resident core | human approval for entries | "user prefers concise updates" |
| Sediment | `experience` | episodic | agent may append | "CI restored a stale dependency" |
| Sediment | `projects` | working | agent may append | "docs migration: outline approved" |
| Capability | `experts` | persona | agent may draft | "release reviewer role card" |
| Capability | `skills` | procedural | agent may draft | "four-step release checklist" |
| Capability | `plugins` | tool record | agent may record, after audit | "Playwright smoke runner v1.2" |

The split between **sediment** (what happened and what is true) and **capability** (how to
act next time) keeps episodic evidence from being confused with reusable procedure.
**Discipline** is a separate library because rules must be harder to change than facts.
This is the central lesson from the governance-first companion project:
the write boundary matters more than the storage backend.

## Vault layout

```text
my-memory/
├── .agentmem/
│   ├── config.json        # libraries, budgets, approval policy
│   └── ledger.jsonl       # append-only write/capture/promote/backup log
├── discipline/
│   ├── AGENTS.md          # hard rules, line/byte budgets
│   └── CHANGELOG.md       # dated rule changes
├── sediment/
│   ├── knowledge/         # INDEX.md + KB-xxxx-*.md
│   ├── memory/            # INDEX.md + MEMORY.md, USER.md, IDENTITY.md, SOUL.md
│   ├── experience/        # INDEX.md + EXP-xxxx-*.md
│   └── projects/          # INDEX.md + PRJ-xxxx-*.md
├── capability/
│   ├── experts/           # INDEX.md + PER-xxxx-*.md
│   ├── skills/            # INDEX.md + SKL-xxxx-*.md
│   └── plugins/           # INDEX.md + PLG-xxxx-*.md
└── inbox/                 # fast capture; triaged within 24h
```

## Resident core + archival libraries

`MEMORY.md` is the **resident core memory**: a short file (budget: 48 lines) that an agent
can inject every session. It holds identity, hard rules and routes, not detail. The eight
libraries are **archival memory**, searched on demand with `agentmem search`. This is the
same tiering idea used by Letta/MemGPT and MemOS: keep a small always-on core and retrieve
the rest.

Other resident files (`USER.md`, `IDENTITY.md`, `SOUL.md`) are searchable
but are not schema-audited as entries. They are edited directly and should stay short.

## Why not just a vector store?

| Typical memory layer | 3L8L |
|---|---|
| Stores everything, filters later | Separates write permission before storage |
| Silent overwrite or delete | Supersession keeps old facts with `valid_to` |
| Answer quality is the only test | Mechanical gates: budgets, links, indexes, secrets |
| Needs an LLM to remember | Works offline; lexical + graph recall is deterministic |
| Memory as a black box | Every hit explains its score; every write hits the ledger |

Vector search is useful, but it is not a governance mechanism. v0.1 intentionally ships
without embeddings so a clean checkout works everywhere; optional backends are on the
[roadmap](../ROADMAP.md).

## Memory types and subjects

The [landscape survey](05-landscape.md) uses three axes from Awesome-Agent-Memory:
memory substrate, cognitive mechanism and memory subject. The mapping from those axes to
the eight libraries is in [04-memory-types.md](04-memory-types.md).

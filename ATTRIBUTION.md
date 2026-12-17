# Attribution

This project is original code and prose. It studies the public design of the
following projects and adapts their ideas (not their source code):

| Project | Idea studied | How it shows up here |
|---|---|---|
| [mem0](https://github.com/mem0ai/mem0) | ADD-only accumulation, multi-signal retrieval, temporal reasoning | Append-based memory; BM25 + tags + title + graph signals; `valid_from` / `last_verified` |
| [Graphiti / Zep](https://github.com/getzep/graphiti) | Bi-temporal context graph, fact invalidation instead of deletion, episodes as provenance | `status: superseded`, `superseded_by`, `valid_to`, `source` on every entry |
| [Cognee](https://github.com/topoteretes/cognee) | Session memory vs permanent memory; `remember / recall / improve / forget` loop | `inbox/` capture, explicit `promote`, audit and backup loop |
| [MemOS](https://github.com/MemTensor/MemOS) | Unified memory API; memory cubes; feedback/correction | One CLI (`agentmem`), per-library namespaces, ledger + correction by supersession |
| [A-MEM](https://github.com/agiresearch/A-mem) | Zettelkasten note attributes, automatic linking, memory evolution | Structured frontmatter, `links`, graph expansion during recall |
| [HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) | Associative multi-hop retrieval over a knowledge graph | 1-hop graph bonus in search; graph export (Mermaid/DOT/JSON) |
| [LangMem](https://github.com/langchain-ai/langmem) | Semantic / episodic / procedural memory; hot-path tools + background consolidation | Library types map to memory kinds; `capture` vs `promote` |
| [GraphRAG](https://github.com/microsoft/graphrag) | Entity/relationship extraction and graph structure for retrieval | Link graph and degree-based hub visibility |
| [Letta / MemGPT](https://github.com/letta-ai/letta) | Tiered memory: resident core vs archival | `MEMORY.md` (<= 48 lines) + eight libraries as archival memory |
| [Awesome-Agent-Memory](https://github.com/AgentMemoryWorld/Awesome-Agent-Memory) | Taxonomy: substrate, cognitive mechanism, subject | Three layers, eight libraries, memory-type table in `docs/04-memory-types.md` |
| [anthropics/skills](https://github.com/anthropics/skills) | Skills as folders with `SKILL.md` | Procedural library and skill entries |
| [OpenClaw](https://github.com/openclaw/openclaw) | Local-first assistant control plane, skills and security posture | Local-first design, untrusted-input stance, security policy |
| [Agent Harness Playbook](https://github.com/mozunking/aiagent-harness-engineering) | Write boundary, hard budgets, auditable rules | Independent discipline library, human promotion gate, CI-enforced budgets |

Star counts and project details are dated in [`docs/05-landscape.md`](docs/05-landscape.md).
If you believe an attribution is missing or wrong, please open an issue.

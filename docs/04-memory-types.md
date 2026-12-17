# Memory types and where to write

The three-axis vocabulary comes from the [Awesome-Agent-Memory](05-landscape.md) survey:
**substrate** (what form), **cognitive mechanism** (how it functions) and **subject**
(who it serves). 3L8L is an external, file-based substrate; it maps functions and subjects
to libraries.

## Cognitive mechanism -> library

| Mechanism | What it holds | 3L8L library | Typical fields |
|---|---|---|---|
| Working | current task state, open loops | `projects`, `MEMORY.md` | goal, state, next action |
| Episodic | dated interaction traces, failures, decisions | `experience` | date, source, incident |
| Semantic | verified facts, values, versions, conventions | `knowledge` | source, confidence, valid_from |
| Procedural | replayable steps, playbooks, checklists | `skills` | steps, prerequisites, verification |
| Profile / identity | stable preferences, assistant identity | `memory` + resident files | user, preference, role |
| Rules | what is never allowed, budgets | `discipline` | rule id, budget, review date |
| Persona | reusable role cards for experts | `experts` | expertise, boundaries |
| Tool memory | external tools and their audit records | `plugins` | version, license, install note |

## Subject -> library

- **User-centric memory**: `memory` (profile, preferences), `projects` (user goals).
- **Agent-centric memory**: `experience` (trajectories), `skills` (learned procedures),
  `experts` (role behavior), `discipline` (self-governance).
- **Shared project memory**: `projects`, `knowledge`.

## Deciding where an entry belongs

Ask in order:

1. **Is it a hard constraint or budget?** -> `discipline` / `AGENTS.md` (human only).
2. **Is it a reusable sequence of actions?** -> `skills`.
3. **Is it a stable, verifiable fact or value?** -> `knowledge` (approval required).
4. **Is it a stable fact about the user or the assistant?** -> `memory` (approval required).
5. **Did it happen at a specific time?** -> `experience` (append only).
6. **Is it state for an ongoing effort?** -> `projects`.
7. **Is it a role to adopt?** -> `experts`.
8. **Is it an external tool record?** -> `plugins`.

If two options seem plausible, prefer the least powerful one. A fact can be promoted later
from experience to knowledge with `--approve`; the reverse (a rule silently demoted into a
note) should not happen.

## Status and time

- `active`: current and searchable by default.
- `superseded`: replaced by another entry; requires `superseded_by` and `valid_to`; hidden
  from default recall, kept for history.
- `archived`: no longer relevant but intentionally kept; hidden from default recall.
- `valid_from` / `valid_to`: when a fact was true, not when the file was written.
- `last_verified`: when a human or agent last checked it against the source.

## Substrate comparison

| Substrate | Strength | Trade-off | 3L8L stance |
|---|---|---|---|
| Flat Markdown vault | Inspectable, diffable, tool-agnostic | No ANN speed at millions of entries | **default** |
| Vector store | Paraphrase recall at scale | Needs embeddings, harder to audit | optional later |
| Property graph DB | Rich multi-hop queries | Operational cost, schema overhead | links + local graph now |
| Parametric / fine-tuned | Zero retrieval latency | Opaque, expensive to correct | out of scope |

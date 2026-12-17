# Roadmap

## v0.1 (current)
- 3L8L vault layout, governed writes, hybrid recall, audit gates, graph export, backup.
- Example vault and CI with clean-pass + seeded-failure tests.

## v0.2
- `agentmem verify` for signed backups and tamper checks.
- Optional export adapters (JSONL) for interoperability with external memory stores.
- Pluggable tokenizers while keeping the stdlib-only default.
- Supersession helper: `agentmem supersede OLD --title ...` that sets `valid_to` atomically.

## v0.3
- Retrieval evaluation harness with a public synthetic benchmark (no invented numbers).
- Optional embedding backend behind an extra; default remains lexical + graph.
- MCP server exposing `search`, `capture`, `promote` with approval gates.

## Explicit non-goals
- No hosted service or telemetry.
- No automatic promotion into knowledge or discipline.
- No auto-published Pages site; releases are explicit tags.
- No silent rewriting of history: supersession preserves the old entry.

Ideas and corrections are welcome in Discussions or Issues.

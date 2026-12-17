# Write governance

Most agent memory failures are not retrieval failures. They are **write failures**:
an inference becomes a fact, a stale preference survives forever, a rule grows without a
budget, or a checker writes the same file it is supposed to judge. The gates in this
project target those failures.

## The write boundary

| Actor | May write | Requires approval |
|---|---|---|
| Agent | `experience`, `projects`, `inbox/` | no |
| Agent | `knowledge`, `memory` | **yes** (`--approve`) |
| Agent | `experts`, `skills`, `plugins` | drafts allowed; human review recommended |
| Human | any library, including `discipline/AGENTS.md` | — |

The enforcement lives in `Vault.add_entry`: writing to `knowledge` or `memory` without
`approve=True` raises `ApprovalRequired` and the CLI exits with code 2. The approval is
recorded in `.agentmem/ledger.jsonl` (`approved: true`). This is a mechanical record, not
a cryptographic proof of who clicked; pair it with your own review process for regulated
use.

## Entry schema

```yaml
---
id: KB-0002
title: CI cache key includes lockfile hash
type: semantic
tags: [ci, cache]
created: 2026-12-17
last_verified: 2026-12-17
source: handbook:v2
confidence: high
status: active
valid_from: 2026-12-10
links: [EXP-0001]
---
Body text.
```

| Field | Rule |
|---|---|
| `id` | `<PREFIX>-<NNNN>`, unique, filename starts with it |
| `title` | non-empty; duplicate titles are warnings |
| `type` | must match the library (`semantic`, `profile`, `episodic`, `working`, `persona`, `procedural`, `tool`) |
| `tags` | YAML list, used by recall weighting |
| `created` | `YYYY-MM-DD` |
| `last_verified` | `YYYY-MM-DD`; older than 180 days is a staleness warning |
| `source` | where the fact came from (session, handbook, URL, ticket) |
| `confidence` | `high`, `medium` or `low`; a small recall nudge, not a truth guarantee |
| `status` | `active`, `superseded` or `archived` |
| `valid_from` | when the fact became true (defaults to creation date) |
| `valid_to` | required when `status: superseded` |
| `superseded_by` | required when `status: superseded` and must resolve to an entry |
| `links` | optional list of entry IDs; broken links are errors |

## Supersession, not overwrite

A fact that changed is never deleted. The old entry gets:

```yaml
status: superseded
valid_to: 2026-12-09
superseded_by: KB-0002
```

The replacement entry gets `valid_from: 2026-12-10`. Default recall returns only `active`
entries; `search --all` can retrieve history. This is the bi-temporal pattern studied in
Graphiti/Zep: what was true at a point in time remains queryable, and the current state
never silently rewrites the past.

## Supersede helper

Replace a fact without touching its history:

```bash
agentmem -C my-vault supersede KB-0001 \
  --title "Cache key includes lockfile hash" \
  --body "Use hashFiles in the cache key." \
  --source handbook:v2 --approve
```

It creates `KB-0002`, links it back to `KB-0001`, and rewrites the old entry with
`status: superseded`, `valid_to: <new valid_from>` and `superseded_by: KB-0002` in one
command. Approval rules still apply: superseding a knowledge or memory entry requires
`--approve`, and a missing approval leaves the old entry untouched.

## Capture, triage, promote

1. **Capture** (`agentmem capture --text ... --source ...`) writes a schema-light inbox
   item immediately. It never blocks the current task.
2. **Triage** within 24 hours. Decide one destination; dropping a note is a valid outcome.
3. **Promote** (`agentmem promote INBOX-0001 --to experience`) turns it into a governed
   entry. Promoting into `knowledge` or `memory` needs `--approve`.

This mirrors the `remember -> recall -> improve` loop in Cognee and the hot-path vs
background split in LangMem, without requiring an LLM call.

## Budgets

- `discipline/AGENTS.md` has `lineBudget` and `byteBudget` in frontmatter (defaults:
  147 lines / 43,000 bytes). `audit` fails when either is exceeded.
- `MEMORY.md` has a 48-line budget; it is injected every session and must stay small.
- Overflow order: **split -> merge -> retire disproven -> delete (last resort)**.
  Splitting detail into a library is cheaper than deleting evidence.

Budgets are enforced by CI on the example vault and by `agentmem audit --strict` on your
own vault. See [the companion playbook](https://github.com/mozunking/aiagent-harness-engineering)
for the reasoning behind hard rule budgets.

## Audit codes

`agentmem audit` prints `ERROR`/`WARNING` lines with stable codes:

| Code | Level | Meaning |
|---|---|---|
| `BUDGET_LINES`, `BUDGET_BYTES` | error | rule file exceeds its budget |
| `RESIDENT_BUDGET` | error | resident core memory exceeds its line budget |
| `RULE_MISSING` | error | `discipline/AGENTS.md` is missing |
| `MISSING_FIELD` | error | required frontmatter field is absent |
| `TYPE_MISMATCH` | error | entry type does not match its library |
| `DATE_INVALID` | error | date is not `YYYY-MM-DD` |
| `ID_FILENAME` | error | filename does not start with the entry id |
| `DUPLICATE_ID` | error | two entries share an id |
| `BROKEN_LINK` | error | `links` target does not exist |
| `BROKEN_MDLINK` | error | relative Markdown link target does not exist |
| `BROKEN_SUPERSEDED_BY` | error | replacement id does not exist |
| `SUPERSEDED_MISSING` | error | superseded entry lacks `valid_to` or `superseded_by` |
| `UNREGISTERED` | error | entry is not listed in its library `INDEX.md` |
| `INDEX_MISSING` | error | library index file is missing |
| `SECRET` | error | credential-shaped string found in rules, entries, resident core or inbox |
| `STALE` | warning | `last_verified` is older than the configured limit |
| `LOCAL_PATH` | warning | machine-specific absolute path in rules, entries, resident core or inbox |
| `DUPLICATE_TITLE` | warning | two entries share a title |
| `INBOX_PENDING` | info | captured items await triage |

`--strict` treats warnings as failures. `--json` emits machine-readable output for CI.

## Prove the gate can fail

`scripts/smoke.sh` does three things in CI: a clean vault passes `audit --strict`; a
seeded line-budget overflow must fail with `BUDGET_LINES`; a knowledge write without
`--approve` must be refused. A gate that has never failed is just a decoration.

# Hybrid recall

![Hybrid recall pipeline](../assets/recall.svg)

`agentmem search` is a deterministic, offline hybrid retriever. It combines field-weighted
lexical matching, bilingual tokenization, freshness/confidence nudges and a one-hop link
graph. No API key and no embedding model are required for v0.1.

## Pipeline

1. **Tokenize** the query and every entry:
   - Latin words and numbers: `[a-z0-9_]+`
   - CJK runs: characters plus character bigrams
   Example: `部署预算` becomes `部`, `署`, `预`, `算`, `部署`, `署预`, `预算`; unigrams
   keep single-character queries working, bigrams keep multi-character matches precise,
   and no dictionary or segmentation model is needed.
2. **Weight fields** by repeating tokens: title x3, tags x2, frontmatter
   `name`/`description` x2, id x1, relative path x1, body x1. Path and description
   tokens make skill and role-card trigger text searchable.
3. **Score with BM25** (`k1 = 1.5`, `b = 0.75`) over the weighted token stream.
4. **Boost field coverage** for matching documents: `×(1 + 0.45×title_cov +
   0.15×tag_cov)`, where coverage is the share of query terms present in the title/tags.
5. **Nudge** active matches by freshness (`last_verified`, 365-day decay, floor 0.85) and
   confidence (`high` x1.05, `medium` x1.0, `low` x0.95).
6. **Expand the graph**: for the 20 strongest seed hits, a link to another entry adds up to
   20% of the seed's score to the linked entry (one hop). This borrows the associative
   intuition of HippoRAG and A-MEM without requiring a graph database.
7. **Filter and rank**: `status: active` only by default; `--all` includes superseded and
   archived entries. Return top-k with `--explain` reasons.

## Example

```console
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

Scores are relative to the query and corpus; do not compare them across vaults.

## Why these signals

- **Lexical BM25** is fast, offline and good for names, versions, error codes and exact
  identifiers. It is also easy to test.
- **CJK bigrams** avoid a heavy tokenizer dependency while supporting Chinese queries.
- **Recency** prefers recently verified facts but never makes old facts disappear.
- **Graph expansion** surfaces the linked episode or procedure when a fact matches, which
  is often what an agent actually needs next ("why do we believe this?").
- **Explainability**: every result carries the matched terms and graph source, so a user
  can audit a recall without trusting a score.

## Interoperability and limits

- v0.1 is lexical + graph; synonyms and paraphrases are not handled well. Use explicit
  tags and links to bridge vocabulary.
- No dense retrieval yet. An embedding backend can be added behind an extra without
  changing the vault format (see [roadmap](../ROADMAP.md)).
- The graph is one hop. Multi-hop path scoring (HippoRAG-style) is future work.
- Search reads Markdown only; the optional JSONL export adapter is planned.
- Hidden files and `INDEX.md`/`README.md` are not indexed; resident files are.

## Evaluation harness

Recall changes are regression-tested with a small JSON query set:

```json
{"k": 5, "queries": [{"query": "cache lockfile", "expect": ["KB-0002"]}]}
```

```console
$ agentmem -C examples/vault eval eval/queries.json
PASS rank=1 query='cache lockfile hash' expect=KB-0002 got=KB-0002,EXP-0001,SKL-0001
...
Eval: 24/24 queries passed · recall@5=1.000 · MRR=0.979 · PASS
```

A query passes only when every expected id is in the top-k results. Use `"all": true`
on a query to include superseded/archived entries, and add the command to CI so a
retrieval tweak cannot silently drop known answers.

## Hooking it into an agent

There are three integration points, all optional:

1. **Resident core**: inject `sediment/memory/MEMORY.md` at session start (48 lines).
2. **Hot-path tool**: expose `agentmem search "<query>" --json` and `agentmem capture`.
3. **Background job**: run `agentmem audit --strict` and a backup after each session.

The repo deliberately does not ship an LLM agent runtime; it is the memory layer an agent
can call. An MCP server exposing these commands with approval gates is on the roadmap.

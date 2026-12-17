# Worked example

`examples/vault` is a small, sanitized vault with nine entries across the eight libraries.
It includes one superseded fact to show bi-temporal history.

## Inspect and audit

```console
$ agentmem -C examples/vault audit --strict
Audit: 9 entries · 0 error(s) · 0 warning(s) · PASS (strict)
```

## Recall with explanations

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
3. [SKL-0001] 2.948  Release checklist
   capability/skills/SKL-0001-release-checklist.md
   bm25:cache,lockfile
   Four-step release gate with audit, smoke, cache-key and tag checks.
```

## History is still there

```console
$ agentmem -C examples/vault search "cache key" --all -k 3
1. [KB-0002] 5.245  CI cache key includes lockfile hash
2. [KB-0001] 5.227  CI cache key excludes lockfile [superseded]
3. [EXP-0001] 4.170  Cache miss after dependency bump
```

## Graph export

```console
$ agentmem -C examples/vault graph --format mermaid
graph LR
  KB_0002["KB-0002 · CI cache key includes lockfile hash"]
  ...
  EXP_0001 --> KB_0001
  EXP_0001 --> KB_0002
```

## Try a governed write

```console
$ agentmem -C my-memory add knowledge --title "Deploy freeze" --body "No deploys on Fridays." --source "handbook"
approval required: writing to 'knowledge' needs human approval; re-run with --approve ...
$ echo $?
2
$ agentmem -C my-memory add knowledge --title "Deploy freeze" --body "No deploys on Fridays." --source "handbook" --approve
added KB-0001 -> sediment/knowledge/KB-0001-deploy-freeze.md
```

The approval is recorded in the ledger; the entry is indexed automatically.

## Recall regression set

```console
$ agentmem -C examples/vault eval eval/queries.json
PASS rank=1 query='cache lockfile hash' expect=KB-0002 got=KB-0002,EXP-0001,SKL-0001
...
Eval: 22/22 queries passed · recall@5=1.000 · MRR=0.977 · PASS
```

## Verify a backup

```console
$ agentmem -C my-memory backup --out /tmp/memory-backup.tar.gz
$ agentmem verify /tmp/memory-backup.tar.gz
verify: OK · /tmp/memory-backup.tar.gz
sha256: ...
files: 21 · entries: 2
```

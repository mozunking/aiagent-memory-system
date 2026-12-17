---
id: EXP-0001
title: Cache miss after dependency bump
type: episodic
tags: [ci, cache, incident]
created: 2026-12-17
last_verified: 2026-12-17
source: session:2026-12-11
confidence: medium
status: active
valid_from: 2026-12-17
links: [KB-0001, KB-0002]
summary: Stale dependency tree restored because the cache key ignored the lockfile.
---
Observed on 2026-12-11: CI restored an old dependency tree after package-lock.json changed. Root cause was the cache key. Fix landed after KB-0002 replaced KB-0001.

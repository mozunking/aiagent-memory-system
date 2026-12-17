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
summary: "Current rule: hash the lockfile in the cache key."
---
Use `hashFiles('**/package-lock.json')` in the CI cache key. Verified against two dependency bumps; stale restores stopped.

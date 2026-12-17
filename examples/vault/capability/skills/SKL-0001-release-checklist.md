---
id: SKL-0001
title: Release checklist
type: procedural
tags: [release, ci]
created: 2026-12-17
last_verified: 2026-12-17
source: playbook:v3
confidence: medium
status: active
valid_from: 2026-12-17
links: [KB-0002]
summary: Four-step release gate with audit, smoke, cache-key and tag checks.
---
1. Run `agentmem audit --strict`.
2. Run the smoke suite on a clean checkout.
3. Check the cache key covers the lockfile (KB-0002).
4. Tag the release and verify CI is green.

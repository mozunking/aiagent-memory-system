---
lineBudget: 147
byteBudget: 43000
lastReviewed: 2026-12-17
version: 0.1
---

# Discipline

> Hard rules for this memory vault. Keep this file short: split details into
> Knowledge, Experience or Skills instead of growing the rule list.

## The write boundary

- **Agent may append**: `experience`, `projects`.
- **Human approval required**: `knowledge`, `memory`, `discipline`.
- **Never overwrite a fact.** Set `status: superseded`, add `superseded_by`
  and `valid_to`, then add the new entry.
- **Every entry carries provenance**: `source`, `created`, `last_verified`.

## Budget

- This file: <= 147 lines and <= 43,000 bytes, enforced by `agentmem audit`.
- Resident core memory (`MEMORY.md`): <= 48 lines.

## Promotion

1. Capture in `inbox/` (fast, no schema debate).
2. Triage within 24h: experience, knowledge, skill or drop.
3. Human approval is required to promote into knowledge or discipline.
4. Re-verify old knowledge before relying on it; stale facts are warnings.

## Entropy control

When over budget: split -> merge -> retire disproven -> delete (last resort).
Never leave a rule that no check enforces.

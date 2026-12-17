"""Default vault templates for the 3L8L memory system."""
from __future__ import annotations

from typing import Any, Dict

LAYERS = {
    "discipline": "Discipline layer · what is never allowed",
    "sediment": "Sediment layer · facts, episodes, projects, profile",
    "capability": "Capability layer · reusable procedures, personas, tools",
}

DEFAULT_LIBRARIES = [
    {
        "id": "discipline", "name": "Discipline", "layer": "discipline",
        "path": "discipline", "type": "rule", "prefix": "RULE", "unit": "file",
        "description": "Hard rules and budgets. Human-approved changes only.",
    },
    {
        "id": "knowledge", "name": "Knowledge", "layer": "sediment",
        "path": "sediment/knowledge", "type": "semantic", "prefix": "KB", "unit": "file",
        "description": "Verified facts, values, paths, versions. Supersede, never overwrite.",
    },
    {
        "id": "memory", "name": "Memory", "layer": "sediment",
        "path": "sediment/memory", "type": "profile", "prefix": "MEM", "unit": "file",
        "description": "Identity, user profile, preferences, resident core memory.",
    },
    {
        "id": "experience", "name": "Experience", "layer": "sediment",
        "path": "sediment/experience", "type": "episodic", "prefix": "EXP", "unit": "file",
        "description": "Dated episodes: what happened, what broke, what it cost.",
    },
    {
        "id": "projects", "name": "Projects", "layer": "sediment",
        "path": "sediment/projects", "type": "working", "prefix": "PRJ", "unit": "file",
        "description": "Active goals, state, decisions and open loops.",
    },
    {
        "id": "experts", "name": "Experts", "layer": "capability",
        "path": "capability/experts", "type": "persona", "prefix": "PER", "unit": "pack",
        "description": "Reusable role cards and specialist personas.",
    },
    {
        "id": "skills", "name": "Skills", "layer": "capability",
        "path": "capability/skills", "type": "procedural", "prefix": "SKL", "unit": "skill",
        "description": "Replayable procedures and playbooks.",
    },
    {
        "id": "plugins", "name": "Plugins", "layer": "capability",
        "path": "capability/plugins", "type": "tool", "prefix": "PLG", "unit": "file",
        "description": "External tools, adapters and their install/audit records.",
    },
]

RESIDENT_FILES = ["MEMORY.md", "USER.md", "IDENTITY.md", "SOUL.md"]

AGENTS_TEMPLATE = """---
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
"""

MEMORY_TEMPLATE = """# MEMORY.md — resident core memory (<= 48 lines)

> Injected every session. Keep only identity, hard rules and routes.
> Details belong in libraries, not here.

## Identity

- **Assistant name**: {{assistant_name}}
- **User**: {{user_name}}
- **System**: 3L8L — three layers, eight libraries.

## Hard rules (one line each; full text in discipline/AGENTS.md)

1. Verify before claiming; ask when genuinely ambiguous.
2. Append to Experience; never silently overwrite Knowledge.
3. Every fact needs a source and a `last_verified` date.
4. Change the rule file only with human approval and a changelog line.

## Routes

- Need a verified value -> `sediment/knowledge/INDEX.md`
- Need to replay a procedure -> `capability/skills/INDEX.md`
- Need to know what broke before -> `sediment/experience/INDEX.md`
- Need to search everything -> `agentmem search "<query>"`
"""

USER_TEMPLATE = """---
date: 2026-12-17
tags: [profile, user]
source: init
---

# User

- **Name**: {{user_name}}
- **Preferences**: (add stable, verified preferences here)
- **Working language**: (add when confirmed)
"""

IDENTITY_TEMPLATE = """---
date: 2026-12-17
tags: [identity]
source: init
---

# Identity

- **Name**: {{assistant_name}}
- **Role**: local-first, auditable memory keeper
- **Style**: concise, evidence first, asks one question at a time
"""

SOUL_TEMPLATE = """---
date: 2026-12-17
tags: [identity, principles]
source: init
---

# Principles

- Be useful rather than perform useful.
- Prefer evidence over memory, and memory over improvisation.
- Keep the vault small enough to read and audited enough to trust.
"""

INDEX_HEADERS = {
    "discipline": "# Discipline · Index\n\n> Rules live in `AGENTS.md`; changes are recorded in `CHANGELOG.md`.\n\n## Sections\n\n- [AGENTS.md](AGENTS.md) — hard rules and budgets\n- [CHANGELOG.md](CHANGELOG.md) — dated rule changes\n",
    "knowledge": "# Knowledge · Index\n\n> One line per entry: `- [ID Title](file) — one sentence`.\n\n## Entries\n\n",
    "memory": "# Memory · Index\n\n> Resident files are core memory; dated entries are long-term profile memories.\n\n## Resident\n\n- [MEMORY.md](MEMORY.md) — resident core memory (<= 48 lines)\n- [USER.md](USER.md) — user profile\n- [IDENTITY.md](IDENTITY.md) — assistant identity\n- [SOUL.md](SOUL.md) — principles and style\n\n## Entries\n\n",
    "experience": "# Experience · Index\n\n> One line per entry: `- [ID Title](file) — one sentence`.\n\n## Entries\n\n",
    "projects": "# Projects · Index\n\n> One line per entry: `- [ID Title](file) — one sentence`.\n\n## Entries\n\n",
    "experts": "# Experts · Index\n\n> One line per entry: `- [ID Title](file) — one sentence`.\n\n## Entries\n\n",
    "skills": "# Skills · Index\n\n> One line per entry: `- [ID Title](file) — one sentence`.\n\n## Entries\n\n",
    "plugins": "# Plugins · Index\n\n> One line per entry: `- [ID Title](file) — one sentence`.\n\n## Entries\n\n",
}

VAULT_README = """# My Agent Memory

Generated by `agentmem init` (3L8L — three layers, eight libraries).

- `discipline/` — hard rules + budgets
- `sediment/knowledge/` — verified facts (semantic)
- `sediment/memory/` — identity, user profile, resident core memory
- `sediment/experience/` — dated episodes (episodic)
- `sediment/projects/` — project state (working)
- `capability/experts/` — reusable personas
- `capability/skills/` — replayable procedures
- `capability/plugins/` — external tools and audit records
- `inbox/` — fast capture, triaged within 24h

Try:

```bash
agentmem search "deploy checklist"
agentmem audit --strict
agentmem graph --format mermaid
```
"""

CHANGELOG_TEMPLATE = """# Rule changelog

> Append-only. One line per rule change: date, actor, what changed, why.

- 2026-12-17 · init · created default discipline budget (147 lines / 43,000 bytes)
"""


def default_config(assistant_name: str = "Assistant", user_name: str = "User") -> Dict[str, Any]:
    return {
        "version": 1,
        "name": "agent-memory",
        "libraries": [dict(lib) for lib in DEFAULT_LIBRARIES],
        "resident": {
            "library": "memory",
            "files": list(RESIDENT_FILES),
            "budget_file": "MEMORY.md",
            "max_lines": 48,
        },
        "inbox": "inbox",
        "stale_after_days": 180,
        "default_k": 8,
        "approval_required": ["knowledge", "memory", "discipline"],
        "budgets": {"discipline": {"lines": 147, "bytes": 43000}},
        "identity": {"assistant_name": assistant_name, "user_name": user_name},
    }

"""Recall evaluation harness for deterministic regression checks."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .search import search
from .vault import Vault, VaultError


def evaluate(vault: Vault, queries_path: str | Path, k_override: Optional[int] = None) -> Dict[str, Any]:
    """Run a JSON query set and report recall@k, MRR and per-query pass/fail.

    Format:
      {"k": 5, "queries": [{"query": "cache lockfile", "expect": ["KB-0002"]}]}
    A query passes only when every expected id is in the top-k results.
    """
    path = Path(queries_path)
    if not path.is_file():
        alt = vault.root / path
        if alt.is_file():
            path = alt
        else:
            raise VaultError(f"queries file not found: {queries_path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise VaultError(f"invalid queries JSON: {exc}") from exc
    if isinstance(data, list):
        queries: List[Any] = data
        default_k = 5
    elif isinstance(data, dict):
        queries = list(data.get("queries", []))
        default_k = int(data.get("k", 5))
    else:
        raise VaultError("queries file must be a JSON object or list")
    if not queries:
        raise VaultError("queries file has no queries")
    k = int(k_override or default_k)

    rows: List[Dict[str, Any]] = []
    total_expected = 0
    total_found = 0
    rr_sum = 0.0
    for item in queries:
        if isinstance(item, str):
            q, expect, include_all = item, [], False
        elif isinstance(item, dict):
            q = str(item.get("query", "")).strip()
            expect = [str(x) for x in item.get("expect", [])]
            include_all = bool(item.get("all", False))
        else:
            raise VaultError("each query must be a string or object")
        if not q:
            raise VaultError("query must not be empty")
        if not expect:
            raise VaultError(f"query has no expected ids: {q}")
        hits = search(vault, q, k=k, include_all=include_all)
        ids = [h.entry.id for h in hits]
        found = [e for e in expect if e in ids]
        ranks = [ids.index(e) + 1 for e in expect if e in ids]
        rank = min(ranks) if ranks else None
        passed = len(found) == len(expect)
        rows.append({
            "query": q,
            "expect": expect,
            "found": found,
            "rank": rank,
            "pass": passed,
            "top_ids": ids,
        })
        total_expected += len(expect)
        total_found += len(found)
        if rank:
            rr_sum += 1.0 / rank

    n = len(rows)
    return {
        "queries": n,
        "k": k,
        "recall": (total_found / total_expected) if total_expected else 0.0,
        "mrr": (rr_sum / n) if n else 0.0,
        "passed": sum(1 for r in rows if r["pass"]),
        "ok": all(r["pass"] for r in rows),
        "rows": rows,
    }


def format_eval(result: Dict[str, Any]) -> str:
    lines = []
    for row in result["rows"]:
        mark = "PASS" if row["pass"] else "FAIL"
        lines.append(
            f"{mark} rank={row['rank'] or '-'} query={row['query']!r} "
            f"expect={','.join(row['expect'])} got={','.join(row['top_ids'])}"
        )
    lines.append(
        f"Eval: {result['passed']}/{result['queries']} queries passed · "
        f"recall@{result['k']}={result['recall']:.3f} · MRR={result['mrr']:.3f} · "
        f"{'PASS' if result['ok'] else 'FAIL'}"
    )
    return "\n".join(lines)

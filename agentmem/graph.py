"""Build and export a link graph (frontmatter links + relative markdown links)."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Set, Tuple
from urllib.parse import unquote

from .vault import Entry, Vault

_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)")
_FENCE_RE = re.compile(r"^```.*?^```", re.S | re.M)
_INLINE_RE = re.compile(r"`[^`\n]*`")


def _links_of(entry: Entry) -> List[str]:
    value = entry.meta.get("links")
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if isinstance(value, str) and value.strip():
        return [x.strip() for x in value.split(",") if x.strip()]
    return []


def build_graph(vault: Vault) -> Dict[str, Any]:
    entries = vault.iter_entries(include_resident=True)
    by_id = {e.id: e for e in entries}
    by_path = {e.path.resolve(): e for e in entries}
    nodes = [{
        "id": e.id,
        "title": e.title,
        "library": e.library,
        "status": e.status,
        "path": e.rel,
    } for e in entries]
    edges: List[Dict[str, Any]] = []
    seen: Set[Tuple[str, str, str]] = set()

    def add_edge(src: Entry, dst_id: str, kind: str) -> None:
        if dst_id not in by_id or dst_id == src.id:
            return
        key = (src.id, dst_id, kind)
        if key in seen:
            return
        seen.add(key)
        edges.append({"source": src.id, "target": dst_id, "kind": kind})

    for e in entries:
        for target in _links_of(e):
            add_edge(e, target, "frontmatter")
        text = _INLINE_RE.sub("", _FENCE_RE.sub("", e.body))
        for raw in _MD_LINK_RE.findall(text):
            if raw.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = unquote(raw.split("#", 1)[0])
            if not target:
                continue
            resolved = (e.path.parent / target).resolve()
            dst = by_path.get(resolved)
            if dst is not None:
                add_edge(e, dst.id, "markdown")

    degree: Dict[str, int] = {n["id"]: 0 for n in nodes}
    for edge in edges:
        degree[edge["source"]] = degree.get(edge["source"], 0) + 1
        degree[edge["target"]] = degree.get(edge["target"], 0) + 1
    for n in nodes:
        n["degree"] = degree.get(n["id"], 0)
    return {"nodes": nodes, "edges": edges}


def _q(text: str) -> str:
    return text.replace('"', "'").replace("\n", " ")


def to_mermaid(graph: Dict[str, Any]) -> str:
    def nid(raw: str) -> str:
        return re.sub(r"\W", "_", raw)
    lines = ["graph LR"]
    for n in graph["nodes"]:
        lines.append(f'  {nid(n["id"])}["{_q(n["id"])} · {_q(n["title"])}"]')
    for e in graph["edges"]:
        lines.append(f"  {nid(e['source'])} --> {nid(e['target'])}")
    return "\n".join(lines) + "\n"


def to_dot(graph: Dict[str, Any]) -> str:
    lines = ["digraph memory {", "  rankdir=LR;",
             '  node [shape=box, style="rounded,filled", fillcolor="#f8fafc", color="#94a3b8"];']
    for n in graph["nodes"]:
        lines.append(f'  "{n["id"]}" [label="{_q(n["id"])}\\n{_q(n["title"])}"];')
    for e in graph["edges"]:
        lines.append(f'  "{e["source"]}" -> "{e["target"]}";')
    lines.append("}")
    return "\n".join(lines) + "\n"


def to_json(graph: Dict[str, Any]) -> str:
    return json.dumps(graph, ensure_ascii=False, indent=2) + "\n"

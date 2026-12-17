"""Command line interface for agentmem (3L8L memory system)."""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__
from .audit import AuditReport, audit as run_audit
from .evaluation import evaluate, format_eval
from .frontmatter import split_frontmatter
from .graph import build_graph, to_dot, to_json, to_mermaid
from .search import Hit, search as run_search
from .vault import ApprovalRequired, Entry, Vault, VaultError, verify_backup


def _split_list(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [x.strip() for x in value.split(",") if x.strip()]


def _vault(args: argparse.Namespace) -> Vault:
    raw = getattr(args, "vault", None) or os.environ.get("AGENTMEM_VAULT") or os.getcwd()
    return Vault(raw)


def _read_input(path: str, flag: str) -> str:
    """Read a user-supplied file, turning OS errors into a clean CLI error."""
    p = Path(path).expanduser()
    try:
        return p.read_text(encoding="utf-8")
    except OSError as exc:
        raise VaultError(f"cannot read {flag} {p}: {exc.strerror or exc}") from exc


def _write_output(path: str, text: str) -> None:
    p = Path(path).expanduser()
    try:
        p.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise VaultError(f"cannot write {p}: {exc.strerror or exc}") from exc


def _print_hits(hits: List[Hit], explain: bool, as_json: bool) -> None:
    if as_json:
        print(json.dumps([h.to_dict() for h in hits], ensure_ascii=False, indent=2))
        return
    if not hits:
        print("no matches")
        return
    for i, h in enumerate(hits, 1):
        status = "" if h.entry.status == "active" else f" [{h.entry.status}]"
        print(f"{i}. [{h.entry.id}] {h.score:.3f}  {h.entry.title}{status}")
        print(f"   {h.entry.rel}")
        if explain:
            print("   " + " | ".join(h.reasons))
            summary = h.entry.summary
            if summary:
                print("   " + summary)


def cmd_init(args: argparse.Namespace) -> int:
    Vault.init(args.path, assistant_name=args.assistant_name, user_name=args.user_name)
    print(f"initialised 3L8L memory vault: {Path(args.path).expanduser().resolve()}")
    print("next: cd into it (or set AGENTMEM_VAULT), then `agentmem audit --strict`")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    vault = _vault(args)
    body = args.body
    if args.body_file:
        body = _read_input(args.body_file, "--body-file")
    if not body:
        raise VaultError("provide --body or --body-file")
    entry = vault.add_entry(
        args.library, args.title, body,
        tags=_split_list(args.tags), source=args.source,
        links=_split_list(args.links), confidence=args.confidence,
        status="active", valid_from=args.valid_from, valid_to=args.valid_to,
        approve=args.approve, summary=args.summary,
    )
    print(f"added {entry.id} -> {entry.rel}")
    return 0


def cmd_supersede(args: argparse.Namespace) -> int:
    vault = _vault(args)
    body = args.body
    if args.body_file:
        body = _read_input(args.body_file, "--body-file")
    if not body:
        raise VaultError("provide --body or --body-file")
    old, new = vault.supersede(
        args.old_id, args.title, body,
        tags=_split_list(args.tags) or None,
        source=args.source,
        links=_split_list(args.links) or None,
        confidence=args.confidence,
        approve=args.approve,
        valid_from=args.valid_from,
        summary=args.summary,
    )
    print(f"superseded {old.id} -> {new.id} ({new.rel})")
    print(f"{old.id}: status=superseded valid_to={old.meta.get('valid_to')} superseded_by={new.id}")
    return 0


def cmd_capture(args: argparse.Namespace) -> int:
    vault = _vault(args)
    text = args.text
    if args.text_file:
        text = _read_input(args.text_file, "--text-file")
    if not text:
        raise VaultError("provide --text or --text-file")
    path = vault.capture(text, source=args.source, title=args.title, tags=_split_list(args.tags))
    print(f"captured -> {path.relative_to(vault.root).as_posix()}")
    print("triage within 24h; promote with `agentmem promote <inbox-id> --to experience`")
    return 0


def cmd_promote(args: argparse.Namespace) -> int:
    vault = _vault(args)
    entry = vault.promote(args.inbox, to_library=args.to, approve=args.approve,
                          tags=_split_list(args.tags) or None)
    print(f"promoted -> {entry.id} in {entry.library} ({entry.rel})")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    vault = _vault(args)
    hits = run_search(vault, " ".join(args.query), k=args.k, library=args.lib,
                      include_all=args.all)
    _print_hits(hits, args.explain, args.json)
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    vault = _vault(args)
    report = run_audit(vault, strict=args.strict)
    if args.json:
        print(json.dumps(report.to_dict(args.strict), ensure_ascii=False, indent=2))
    else:
        print(report.format(args.strict))
    return 0 if report.ok(args.strict) else 1


def cmd_graph(args: argparse.Namespace) -> int:
    vault = _vault(args)
    graph = build_graph(vault)
    if args.format == "mermaid":
        out = to_mermaid(graph)
    elif args.format == "dot":
        out = to_dot(graph)
    else:
        out = to_json(graph)
    if args.out:
        _write_output(args.out, out)
        print(f"wrote {args.out} ({len(graph['nodes'])} nodes, {len(graph['edges'])} edges)")
    else:
        print(out, end="")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    vault = _vault(args)
    entries = vault.iter_entries(library=args.lib, include_resident=True)
    for e in entries:
        if not args.all and not e.resident and e.status != "active":
            continue
        print(f"{e.id}\t{e.library}\t{e.status}\t{e.rel}\t{e.title}")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    vault = _vault(args)
    entries = vault.iter_entries(include_resident=False)
    per_lib: Dict[str, Dict[str, int]] = {}
    tags: Counter = Counter()
    for e in entries:
        stats = per_lib.setdefault(e.library, {"active": 0, "superseded": 0, "archived": 0, "total": 0})
        stats["total"] += 1
        if e.status in stats:
            stats[e.status] += 1
        tags.update(e.tags)
    data = {
        "vault": str(vault.root),
        "libraries": len(vault.libraries),
        "entries": len(entries),
        "by_library": per_lib,
        "top_tags": tags.most_common(10),
    }
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(f"vault: {data['vault']}")
        print(f"libraries: {data['libraries']} · entries: {data['entries']}")
        for lib in vault.libraries:
            s = per_lib.get(lib["id"], {"total": 0, "active": 0, "superseded": 0, "archived": 0})
            print(f"  {lib['id']:<11} total={s['total']:<3} active={s['active']:<3} "
                  f"superseded={s['superseded']:<3} archived={s['archived']:<3}")
        if tags:
            print("top tags: " + ", ".join(f"{k}({v})" for k, v in tags.most_common(8)))
    return 0


def cmd_backup(args: argparse.Namespace) -> int:
    vault = _vault(args)
    info = vault.backup(args.out)
    print(f"backup: {info['path']}")
    print(f"size: {info['size']} bytes · files: {info['files']}")
    print(f"sha256: {info['sha256']}")
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    vault = _vault(args)
    result = evaluate(vault, args.queries, k_override=args.k)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_eval(result))
    return 0 if result["ok"] else 1


def cmd_verify(args: argparse.Namespace) -> int:
    info = verify_backup(args.backup)
    print(f"verify: OK · {info['path']}")
    print(f"sha256: {info['sha256']}")
    print(f"files: {info['files']} · entries: {info['entries']}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    vault = _vault(args)
    report = run_audit(vault)
    print(f"agentmem {__version__} · python {sys.version.split()[0]}")
    print(f"vault: {vault.root}")
    print(f"libraries: {len(vault.libraries)} · entries: {report.entries} · "
          f"errors: {len(report.errors)} · warnings: {len(report.warnings)}")
    counts = report.counts
    if "discipline_lines" in counts:
        print(f"discipline: {counts['discipline_lines']} lines / {counts.get('discipline_bytes', 0)} bytes")
    if "resident_lines" in counts:
        print(f"resident core: {counts['resident_lines']} lines")
    print("hint: `agentmem audit --strict` for the full gate")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agentmem",
        description="3L8L — a local-first, auditable memory system for AI agents.",
    )
    p.add_argument("-V", "--version", action="version", version=f"agentmem {__version__}")
    p.add_argument("-C", "--vault", default=None, help="vault directory (default: $AGENTMEM_VAULT or cwd)")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("init", help="create a new vault")
    s.add_argument("path")
    s.add_argument("--assistant-name", default="Assistant")
    s.add_argument("--user-name", default="User")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("add", help="add an entry (governed write)")
    s.add_argument("library")
    s.add_argument("--title", required=True)
    s.add_argument("--body")
    s.add_argument("--body-file")
    s.add_argument("--tags", default="")
    s.add_argument("--source", default="manual")
    s.add_argument("--links", default="")
    s.add_argument("--confidence", default="medium")
    s.add_argument("--valid-from", default=None)
    s.add_argument("--valid-to", default=None)
    s.add_argument("--summary", default=None)
    s.add_argument("--approve", action="store_true", help="record human approval for governed libraries")
    s.set_defaults(func=cmd_add)

    s = sub.add_parser("capture", help="fast capture into inbox (no schema debate)")
    s.add_argument("--text")
    s.add_argument("--text-file")
    s.add_argument("--title")
    s.add_argument("--tags", default="")
    s.add_argument("--source", default="session")
    s.set_defaults(func=cmd_capture)

    s = sub.add_parser("promote", help="promote an inbox item into a library")
    s.add_argument("inbox")
    s.add_argument("--to", default="experience")
    s.add_argument("--tags", default="")
    s.add_argument("--approve", action="store_true")
    s.set_defaults(func=cmd_promote)

    s = sub.add_parser("supersede", help="create a replacement and mark the old entry superseded")
    s.add_argument("old_id")
    s.add_argument("--title", required=True)
    s.add_argument("--body")
    s.add_argument("--body-file")
    s.add_argument("--tags", default="")
    s.add_argument("--source", default="manual")
    s.add_argument("--links", default="")
    s.add_argument("--confidence", default=None)
    s.add_argument("--valid-from", default=None)
    s.add_argument("--summary", default=None)
    s.add_argument("--approve", action="store_true")
    s.set_defaults(func=cmd_supersede)

    s = sub.add_parser("search", help="hybrid recall")
    s.add_argument("query", nargs="+")
    s.add_argument("-k", type=int, default=8)
    s.add_argument("--lib", default=None)
    s.add_argument("--all", action="store_true", help="include superseded/archived entries")
    s.add_argument("--json", action="store_true")
    s.add_argument("--explain", action="store_true")
    s.set_defaults(func=cmd_search)

    s = sub.add_parser("eval", help="run a JSON recall evaluation set")
    s.add_argument("queries")
    s.add_argument("-k", type=int, default=None)
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_eval)

    s = sub.add_parser("audit", help="mechanical governance checks")
    s.add_argument("--strict", action="store_true", help="warnings also fail the gate")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_audit)

    s = sub.add_parser("graph", help="export the memory link graph")
    s.add_argument("--format", choices=["mermaid", "dot", "json"], default="mermaid")
    s.add_argument("--out", default=None)
    s.set_defaults(func=cmd_graph)

    s = sub.add_parser("list", help="list entries")
    s.add_argument("--lib", default=None)
    s.add_argument("--all", action="store_true")
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("stats", help="vault statistics")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_stats)

    s = sub.add_parser("backup", help="create a verifiable tar.gz backup")
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_backup)

    s = sub.add_parser("verify", help="verify a backup tar.gz and its sha256 sidecar")
    s.add_argument("backup")
    s.set_defaults(func=cmd_verify)

    s = sub.add_parser("doctor", help="quick vault health summary")
    s.set_defaults(func=cmd_doctor)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ApprovalRequired as exc:
        print(f"approval required: {exc}", file=sys.stderr)
        return 2
    except VaultError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

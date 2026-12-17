"""Vault model: layout, entries, governed writes, ledger, inbox and backups."""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import tarfile
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from . import templates
from .frontmatter import dump_frontmatter, split_frontmatter

try:  # POSIX only; the ledger still works without locking elsewhere
    import fcntl
except Exception:  # pragma: no cover
    fcntl = None  # type: ignore


class VaultError(Exception):
    """User-facing error (bad library, missing vault, bad input)."""


class ApprovalRequired(VaultError):
    """Raised when a write crosses the agent/human boundary without approval."""


@dataclass
class Entry:
    path: Path
    rel: str
    library: str
    meta: Dict[str, Any] = field(default_factory=dict)
    body: str = ""
    resident: bool = False
    _priority: int = 0

    @property
    def id(self) -> str:
        value = self.meta.get("id")
        if value:
            return str(value)
        return "CORE-" + self.path.stem

    @property
    def title(self) -> str:
        value = self.meta.get("title")
        return str(value) if value else self.path.stem

    @property
    def status(self) -> str:
        value = self.meta.get("status")
        return str(value) if value else "active"

    @property
    def tags(self) -> List[str]:
        value = self.meta.get("tags")
        if isinstance(value, list):
            return [str(x) for x in value]
        if value:
            return [str(value)]
        return []

    @property
    def summary(self) -> str:
        value = self.meta.get("summary")
        if value:
            return str(value)
        for line in self.body.splitlines():
            line = line.strip().lstrip("#>-* ").strip()
            if line:
                return line[:140]
        return ""


def _today() -> _dt.date:
    return _dt.date.today()


def _iso(d: Any) -> Optional[str]:
    if d is None or d == "":
        return None
    if isinstance(d, (_dt.date, _dt.datetime)):
        return d.isoformat()[:10] if isinstance(d, _dt.date) and not isinstance(d, _dt.datetime) else d.date().isoformat()
    s = str(d).strip()
    return s[:10] if s else None


class Vault:
    """A 3L8L vault rooted at a directory containing `.agentmem/config.json`."""

    def __init__(self, root: str | Path):
        self.root = Path(root).expanduser().resolve()
        cfg_path = self.root / ".agentmem" / "config.json"
        if not cfg_path.is_file():
            raise VaultError(f"not a memory vault (missing {cfg_path}); run `agentmem init` first")
        try:
            self.config: Dict[str, Any] = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise VaultError(f"cannot read vault config: {exc}") from exc
        self.libraries: List[Dict[str, Any]] = list(self.config.get("libraries", []))
        if not self.libraries:
            raise VaultError("vault config has no libraries")

    # ------------------------------------------------------------------ init
    @classmethod
    def init(cls, root: str | Path, assistant_name: str = "Assistant",
             user_name: str = "User") -> "Vault":
        p = Path(root).expanduser().resolve()
        if p.exists() and any(p.iterdir()):
            raise VaultError(f"refusing to initialise non-empty directory: {p}")
        p.mkdir(parents=True, exist_ok=True)
        cfg = templates.default_config(assistant_name, user_name)
        for lib in cfg["libraries"]:
            (p / lib["path"]).mkdir(parents=True, exist_ok=True)
        (p / ".agentmem").mkdir(exist_ok=True)
        (p / ".agentmem" / "config.json").write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (p / "README.md").write_text(templates.VAULT_README, encoding="utf-8")
        inbox = p / cfg["inbox"]
        inbox.mkdir(parents=True, exist_ok=True)
        (inbox / "README.md").write_text(
            "# Inbox\n\nFast capture. Triage within 24h: experience / knowledge / skill / drop.\n",
            encoding="utf-8")
        # discipline files
        disc = p / "discipline"
        (disc / "AGENTS.md").write_text(templates.AGENTS_TEMPLATE, encoding="utf-8")
        (disc / "CHANGELOG.md").write_text(templates.CHANGELOG_TEMPLATE, encoding="utf-8")
        # index files
        for lib in cfg["libraries"]:
            idx = p / lib["path"] / "INDEX.md"
            if not idx.exists():
                idx.write_text(
                    templates.INDEX_HEADERS.get(lib["id"], f"# {lib['name']} · Index\n\n## Entries\n\n"),
                    encoding="utf-8")
        # resident files
        mem = p / "sediment" / "memory"
        repl = {"{{assistant_name}}": assistant_name, "{{user_name}}": user_name}
        for name, tmpl in (
            ("MEMORY.md", templates.MEMORY_TEMPLATE),
            ("USER.md", templates.USER_TEMPLATE),
            ("IDENTITY.md", templates.IDENTITY_TEMPLATE),
            ("SOUL.md", templates.SOUL_TEMPLATE),
        ):
            text = tmpl
            for k, v in repl.items():
                text = text.replace(k, v)
            (mem / name).write_text(text, encoding="utf-8")
        (p / ".agentmem" / "ledger.jsonl").write_text("", encoding="utf-8")
        v = cls(p)
        v._ledger("init", actor="human", details={"assistant_name": assistant_name, "user_name": user_name})
        return v

    # --------------------------------------------------------------- helpers
    def lib(self, lib_id: str) -> Dict[str, Any]:
        for lib in self.libraries:
            if lib["id"] == lib_id:
                return lib
        raise VaultError(f"unknown library: {lib_id} (available: {', '.join(l['id'] for l in self.libraries)})")

    def lib_path(self, lib_id: str) -> Path:
        return self.root / self.lib(lib_id)["path"]

    def resident_files(self) -> List[str]:
        return list(self.config.get("resident", {}).get("files", []))

    def _ledger(self, action: str, actor: str = "agent", **fields: Any) -> None:
        path = self.root / ".agentmem" / "ledger.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "ts": _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat(),
            "action": action,
            "actor": actor,
            **fields,
        }
        line = json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
        with open(path, "a", encoding="utf-8") as fh:
            if fcntl is not None:
                try:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
                except Exception:
                    pass
            fh.write(line)
            fh.flush()
            if fcntl is not None:
                try:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                except Exception:
                    pass

    def iter_entries(self, library: Optional[str] = None,
                     include_resident: bool = False) -> List[Entry]:
        out: List[Entry] = []
        for lib in self.libraries:
            if library and lib["id"] != library:
                continue
            if lib["id"] == "discipline":
                continue
            base = self.root / lib["path"]
            if not base.exists():
                continue
            residents = set(self.resident_files()) if lib["id"] == self.config.get("resident", {}).get("library") else set()
            for path in sorted(base.rglob("*.md")):
                if any(part.startswith(".") for part in path.relative_to(base).parts):
                    continue
                if path.name in ("INDEX.md", "README.md"):
                    continue
                is_resident = path.name in residents and path.parent == base
                if is_resident and not include_resident:
                    continue
                try:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue
                meta, body = split_frontmatter(text)
                out.append(Entry(
                    path=path,
                    rel=path.relative_to(self.root).as_posix(),
                    library=lib["id"],
                    meta=meta,
                    body=body,
                    resident=is_resident,
                ))
        return out

    def entry_map(self, include_resident: bool = False) -> Dict[str, Entry]:
        return {e.id: e for e in self.iter_entries(include_resident=include_resident)}

    def next_id(self, lib_id: str) -> str:
        lib = self.lib(lib_id)
        prefix = lib.get("prefix", lib_id.upper()[:3])
        pattern = re.compile(r"^" + re.escape(prefix) + r"-([0-9]+)")
        maximum = 0
        for path in self.lib_path(lib_id).rglob("*.md"):
            m = pattern.match(path.name)
            if m:
                maximum = max(maximum, int(m.group(1)))
        for entry in self.iter_entries(library=lib_id, include_resident=True):
            m = pattern.match(entry.id)
            if m:
                maximum = max(maximum, int(m.group(1)))
        return f"{prefix}-{maximum + 1:04d}"

    @staticmethod
    def _slug(title: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        slug = re.sub(r"-{2,}", "-", slug)[:48].strip("-")
        return slug or "note"

    def _ensure_index(self, lib_id: str) -> Path:
        idx = self.lib_path(lib_id) / "INDEX.md"
        if not idx.exists():
            lib = self.lib(lib_id)
            idx.write_text(
                templates.INDEX_HEADERS.get(lib_id, f"# {lib['name']} · Index\n\n## Entries\n\n"),
                encoding="utf-8")
        return idx

    def _register(self, lib_id: str, entry: Entry) -> None:
        idx = self._ensure_index(lib_id)
        text = idx.read_text(encoding="utf-8")
        if f"]({entry.path.name})" in text:
            return
        if not text.endswith("\n"):
            text += "\n"
        line = f"- [{entry.id} {entry.title}]({entry.path.name}) — {entry.summary or 'no summary'}"
        idx.write_text(text + line + "\n", encoding="utf-8")

    # ---------------------------------------------------------------- writes
    def add_entry(self, library: str, title: str, body: str,
                  tags: Optional[Iterable[str]] = None,
                  source: str = "manual", links: Optional[Iterable[str]] = None,
                  confidence: str = "medium", status: str = "active",
                  valid_from: Optional[str] = None,
                  valid_to: Optional[str] = None,
                  approve: bool = False, actor: str = "agent",
                  today: Optional[_dt.date] = None,
                  summary: Optional[str] = None) -> Entry:
        lib = self.lib(library)
        if library == "discipline":
            raise VaultError("discipline is edited directly in discipline/AGENTS.md (human approval + changelog)")
        title = (title or "").strip()
        if not title:
            raise VaultError("title is required")
        body = (body or "").strip()
        if not body:
            raise VaultError("body is required")
        required_approval = set(self.config.get("approval_required", ["knowledge", "memory", "discipline"]))
        if library in required_approval and not approve:
            raise ApprovalRequired(
                f"writing to '{library}' needs human approval; re-run with --approve (and record who approved)")
        if confidence not in ("high", "medium", "low"):
            raise VaultError("confidence must be high, medium or low")
        if status not in ("active", "superseded", "archived"):
            raise VaultError("status must be active, superseded or archived")
        day = _today() if today is None else today
        iso = day.isoformat()
        entry_id = self.next_id(library)
        tags_list = [str(t).strip() for t in (tags or []) if str(t).strip()]
        meta: Dict[str, Any] = {
            "id": entry_id,
            "title": title,
            "type": lib.get("type", "note"),
            "tags": tags_list,
            "created": iso,
            "last_verified": iso,
            "source": source or "manual",
            "confidence": confidence,
            "status": status,
            "valid_from": valid_from or iso,
        }
        if valid_to:
            meta["valid_to"] = valid_to
        if links:
            meta["links"] = [str(x).strip() for x in links if str(x).strip()]
        if summary:
            meta["summary"] = summary
        filename = f"{entry_id}-{self._slug(title)}.md"
        path = self.lib_path(library) / filename
        text = dump_frontmatter(meta, body)
        path.write_text(text, encoding="utf-8")
        entry = Entry(path=path, rel=path.relative_to(self.root).as_posix(),
                      library=library, meta=meta, body=body)
        self._register(library, entry)
        self._ledger("add", actor=actor, id=entry_id, library=library,
                     path=entry.rel, approved=bool(approve), title=title)
        return entry

    # ---------------------------------------------------------------- inbox
    def inbox_dir(self) -> Path:
        return self.root / str(self.config.get("inbox", "inbox"))

    def capture(self, text: str, source: str = "session", title: Optional[str] = None,
                tags: Optional[Iterable[str]] = None, actor: str = "agent") -> Path:
        text = (text or "").strip()
        if not text:
            raise VaultError("nothing to capture")
        inbox = self.inbox_dir()
        inbox.mkdir(parents=True, exist_ok=True)
        numbers = [int(m.group(1)) for p in inbox.glob("INBOX-[0-9]*.md")
                   if (m := re.match(r"INBOX-([0-9]+)", p.name))]
        nxt = (max(numbers) + 1) if numbers else 1
        t = (title or text.splitlines()[0]).strip()[:90]
        meta = {
            "id": f"INBOX-{nxt:04d}",
            "title": t,
            "tags": [str(x) for x in (tags or [])],
            "captured": _today().isoformat(),
            "source": source or "session",
            "status": "pending",
        }
        path = inbox / f"INBOX-{nxt:04d}.md"
        path.write_text(dump_frontmatter(meta, text), encoding="utf-8")
        self._ledger("capture", actor=actor, id=meta["id"], path=path.relative_to(self.root).as_posix())
        return path

    def promote(self, inbox_ref: str, to_library: str = "experience", approve: bool = False,
                tags: Optional[Iterable[str]] = None, actor: str = "human") -> Entry:
        inbox = self.inbox_dir()
        candidate = Path(inbox_ref)
        if not candidate.is_absolute():
            # Resolve against the inbox first, never against the process cwd.
            options = [inbox / inbox_ref, inbox / (inbox_ref + ".md")]
            resolved = next((p for p in options if p.is_file()), None)
            if resolved is None:
                root_candidate = self.root / inbox_ref
                resolved = root_candidate if root_candidate.is_file() else None
            if resolved is None:
                matches = sorted(inbox.glob(f"*{inbox_ref}*.md"))
                if len(matches) != 1:
                    raise VaultError(f"cannot resolve inbox item: {inbox_ref}")
                resolved = matches[0]
            candidate = resolved
        if not candidate.is_file():
            raise VaultError(f"inbox item not found: {candidate}")
        if candidate.suffix != ".md":
            raise VaultError("inbox item must be a .md file")
        text = candidate.read_text(encoding="utf-8", errors="ignore")
        meta, body = split_frontmatter(text)
        title = str(meta.get("title") or (body.splitlines()[0] if body.splitlines() else "captured note"))
        tags_list = list(tags) if tags is not None else list(meta.get("tags") or [])
        entry = self.add_entry(
            to_library, title, body, tags=tags_list,
            source=str(meta.get("source") or "inbox"),
            approve=approve, actor=actor,
            confidence="medium",
        )
        candidate.unlink()
        self._ledger("promote", actor=actor, id=entry.id, library=to_library,
                     from_path=candidate.relative_to(self.root).as_posix() if candidate.is_relative_to(self.root) else str(candidate),
                     approved=bool(approve))
        return entry

    # ------------------------------------------------------------- supersede
    def supersede(self, old_id: str, title: str, body: str,
                  tags: Optional[Iterable[str]] = None,
                  source: str = "manual",
                  links: Optional[Iterable[str]] = None,
                  confidence: Optional[str] = None,
                  approve: bool = False, actor: str = "agent",
                  today: Optional[_dt.date] = None,
                  summary: Optional[str] = None,
                  valid_from: Optional[str] = None) -> Tuple[Entry, Entry]:
        """Create a replacement entry and mark the old one superseded atomically.

        History is preserved: the old file keeps its body and gets
        status=superseded, superseded_by=<new id>, valid_to=<new valid_from>.
        """
        entries = {e.id: e for e in self.iter_entries()}
        old = entries.get(old_id)
        if old is None:
            raise VaultError(f"entry not found: {old_id}")
        if old.resident:
            raise VaultError("resident core files are edited directly, not superseded")
        if old.status != "active":
            raise VaultError(f"only active entries can be superseded (current status: {old.status})")
        day = _today() if today is None else today
        iso = valid_from or day.isoformat()
        link_list = [str(x).strip() for x in (links or []) if str(x).strip()]
        if old_id not in link_list:
            link_list.append(old_id)
        new = self.add_entry(
            old.library, title, body,
            tags=(list(tags) if tags is not None else old.tags),
            source=source or "manual", links=link_list,
            confidence=confidence or str(old.meta.get("confidence", "medium")),
            status="active", valid_from=iso, approve=approve, actor=actor,
            today=day, summary=summary,
        )
        meta = dict(old.meta)
        meta["status"] = "superseded"
        meta["superseded_by"] = new.id
        meta["valid_to"] = iso
        old.path.write_text(dump_frontmatter(meta, old.body), encoding="utf-8")
        old.meta = meta
        self._ledger("supersede", actor=actor, old=old_id, new=new.id,
                     library=old.library, approved=bool(approve))
        return old, new

    # --------------------------------------------------------------- backup
    def backup(self, out_path: str | Path) -> Dict[str, Any]:
        out = Path(out_path).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        files = sorted(p for p in self.root.rglob("*") if p.is_file())
        with tarfile.open(out, "w:gz") as tar:
            for path in files:
                tar.add(path, arcname=path.relative_to(self.root).as_posix())
        digest = hashlib.sha256(out.read_bytes()).hexdigest()
        (out.parent / (out.name + ".sha256")).write_text(f"{digest}  {out.name}\n", encoding="utf-8")
        self._ledger("backup", actor="agent", path=str(out), sha256=digest)
        return {"path": str(out), "size": out.stat().st_size, "sha256": digest,
                "files": len(files)}


def verify_backup(backup_path: str | Path) -> Dict[str, Any]:
    """Verify a tar.gz backup: sidecar sha256, safe member paths, vault structure."""
    backup = Path(backup_path).expanduser().resolve()
    if not backup.is_file():
        raise VaultError(f"backup not found: {backup}")
    sidecar = backup.parent / (backup.name + ".sha256")
    if not sidecar.is_file():
        raise VaultError(f"missing sha256 sidecar: {sidecar.name}")
    try:
        expected = sidecar.read_text(encoding="utf-8").split()[0].strip().lower()
    except Exception as exc:
        raise VaultError(f"cannot read sha256 sidecar: {exc}") from exc
    digest = hashlib.sha256(backup.read_bytes()).hexdigest()
    if expected != digest:
        raise VaultError("sha256 mismatch: backup does not match its sidecar")
    try:
        with tarfile.open(backup, "r:gz") as tar:
            members = tar.getmembers()
            for m in members:
                p = Path(m.name)
                if p.is_absolute() or ".." in p.parts:
                    raise VaultError(f"unsafe path in backup: {m.name}")
                if not (m.isreg() or m.isdir()):
                    raise VaultError(f"unsupported member type in backup: {m.name}")
            names = {m.name for m in members}
            if ".agentmem/config.json" not in names:
                raise VaultError("not an agentmem backup (missing .agentmem/config.json)")
            with tempfile.TemporaryDirectory() as tmp:
                try:
                    tar.extractall(tmp, filter="data")
                except TypeError:  # Python < 3.12
                    tar.extractall(tmp)
                v = Vault(tmp)
                entries = len(v.iter_entries())
    except tarfile.TarError as exc:
        raise VaultError(f"invalid tar.gz backup: {exc}") from exc
    return {
        "ok": True,
        "path": str(backup),
        "sha256": digest,
        "files": len(members),
        "entries": entries,
    }

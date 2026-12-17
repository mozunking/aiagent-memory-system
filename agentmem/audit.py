"""Mechanical audit: budgets, provenance, links, registration, staleness, secrets."""
from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import unquote

from .frontmatter import split_frontmatter
from .vault import Entry, Vault

REQUIRED_FIELDS = [
    "id", "title", "type", "tags", "created", "last_verified",
    "source", "confidence", "status", "valid_from",
]

# Patterns are assembled from pieces so this source file never contains a live token.
_SECRET_PATTERNS = [
    ("github-token", re.compile("gh" + "p_[A-Za-z0-9]{20,}")),
    ("github-oauth", re.compile("gh" + "o_[A-Za-z0-9]{20,}")),
    ("github-pat", re.compile("github" + "_pat_[A-Za-z0-9_]{20,}")),
    ("api-key", re.compile("sk" + "-[A-Za-z0-9]{20,}")),
    ("aws-key", re.compile("AK" + "IA[0-9A-Z]{16}")),
    ("private-key", re.compile("BEGIN [A-Z ]+PRIVATE" + " KEY")),
    ("bearer", re.compile("Bear" + "er [A-Za-z0-9._-]{20,}")),
]
_LOCAL_PATH_RE = re.compile(r"(?<![\w.])(?:/(?:root|Users|sdcard|home)/[A-Za-z0-9_./-]+)")
_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)")
_FENCE_RE = re.compile(r"^```.*?^```", re.S | re.M)
_INLINE_RE = re.compile(r"`[^`\n]*`")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass
class Issue:
    level: str  # error | warning | info
    code: str
    where: str
    message: str

    def to_dict(self) -> Dict[str, str]:
        return {"level": self.level, "code": self.code, "where": self.where, "message": self.message}


@dataclass
class AuditReport:
    entries: int = 0
    issues: List[Issue] = field(default_factory=list)
    counts: Dict[str, int] = field(default_factory=dict)

    def add(self, level: str, code: str, where: str, message: str) -> None:
        self.issues.append(Issue(level, code, where, message))

    @property
    def errors(self) -> List[Issue]:
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self) -> List[Issue]:
        return [i for i in self.issues if i.level == "warning"]

    def ok(self, strict: bool = False) -> bool:
        if self.errors:
            return False
        if strict and self.warnings:
            return False
        return True

    def format(self, strict: bool = False) -> str:
        lines = []
        for i in self.issues:
            tag = i.level.upper()[:4]
            lines.append(f"{tag} {i.code:<16} {i.where}: {i.message}")
        lines.append(
            f"Audit: {self.entries} entries · {len(self.errors)} error(s) · "
            f"{len(self.warnings)} warning(s) · {'PASS' if self.ok(strict) else 'FAIL'}"
            + (" (strict)" if strict else "")
        )
        return "\n".join(lines)

    def to_dict(self, strict: bool = False) -> Dict[str, Any]:
        return {
            "entries": self.entries,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "ok": self.ok(strict),
            "strict": strict,
            "counts": self.counts,
            "issues": [i.to_dict() for i in self.issues],
        }


def _is_date(value: Any) -> bool:
    if not isinstance(value, str) and not isinstance(value, int):
        return False
    s = str(value)
    if not _DATE_RE.match(s):
        return False
    try:
        _dt.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _parse_date(value: Any) -> Optional[_dt.date]:
    if isinstance(value, str) and _DATE_RE.match(value):
        try:
            return _dt.date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _links_of(entry: Entry) -> List[str]:
    value = entry.meta.get("links")
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if isinstance(value, str) and value.strip():
        return [x.strip() for x in value.split(",") if x.strip()]
    return []


def _scan_text(text: str, where: str, report: AuditReport) -> None:
    for name, pattern in _SECRET_PATTERNS:
        if pattern.search(text):
            report.add("error", "SECRET", where, f"possible {name} literal; remove it and rotate the credential")
    for m in _LOCAL_PATH_RE.finditer(text):
        report.add("warning", "LOCAL_PATH", where, f"machine-specific absolute path: {m.group(0)[:80]}")
        break


def audit(vault: Vault, today: Optional[_dt.date] = None, strict: bool = False) -> AuditReport:
    day = today or _dt.date.today()
    report = AuditReport()
    stale_days = int(vault.config.get("stale_after_days", 180))

    # 1) discipline budgets
    disc_path = vault.lib_path("discipline") / "AGENTS.md"
    if not disc_path.is_file():
        report.add("error", "RULE_MISSING", "discipline/AGENTS.md", "rule file is missing")
    else:
        text = disc_path.read_text(encoding="utf-8", errors="ignore")
        meta, _ = split_frontmatter(text)
        budgets = dict(vault.config.get("budgets", {}).get("discipline", {}))
        try:
            if meta.get("lineBudget"):
                budgets["lines"] = int(meta["lineBudget"])
            if meta.get("byteBudget"):
                budgets["bytes"] = int(meta["byteBudget"])
        except (TypeError, ValueError):
            report.add("error", "BUDGET_INVALID", "discipline/AGENTS.md", "lineBudget/byteBudget must be integers")
        lines = len(text.splitlines())
        nbytes = len(text.encode("utf-8"))
        limit_lines = int(budgets.get("lines", 147))
        limit_bytes = int(budgets.get("bytes", 43000))
        report.counts["discipline_lines"] = lines
        report.counts["discipline_bytes"] = nbytes
        if lines > limit_lines:
            report.add("error", "BUDGET_LINES", "discipline/AGENTS.md",
                       f"{lines} lines exceeds the {limit_lines}-line budget")
        if nbytes > limit_bytes:
            report.add("error", "BUDGET_BYTES", "discipline/AGENTS.md",
                       f"{nbytes} bytes exceeds the {limit_bytes}-byte budget")
        _scan_text(text, "discipline/AGENTS.md", report)

    # 2) resident core memory budget
    resident = vault.config.get("resident", {})
    mem_path = vault.lib_path(resident.get("library", "memory")) / resident.get("budget_file", "MEMORY.md")
    if mem_path.is_file():
        mem_lines = len(mem_path.read_text(encoding="utf-8", errors="ignore").splitlines())
        report.counts["resident_lines"] = mem_lines
        limit = int(resident.get("max_lines", 48))
        if mem_lines > limit:
            report.add("error", "RESIDENT_BUDGET", str(resident.get("budget_file", "MEMORY.md")),
                       f"{mem_lines} lines exceeds the {limit}-line resident budget")

    # 2b) resident core files are injected every session: scan them like entries
    resident_dir = vault.lib_path(resident.get("library", "memory"))
    for name in vault.resident_files():
        path = resident_dir / name
        if path.is_file():
            rel = path.relative_to(vault.root).as_posix()
            _scan_text(path.read_text(encoding="utf-8", errors="ignore"), rel, report)

    # 3) indexes exist + entries
    for lib in vault.libraries:
        if lib["id"] == "discipline":
            continue
        idx = vault.lib_path(lib["id"]) / "INDEX.md"
        if not idx.is_file():
            report.add("error", "INDEX_MISSING", f"{lib['path']}/INDEX.md", "library index is missing")

    entries = vault.iter_entries(include_resident=False)
    report.entries = len(entries)
    by_id: Dict[str, Entry] = {}
    titles: Dict[str, List[str]] = {}
    index_cache: Dict[str, str] = {}

    for e in entries:
        meta = e.meta
        where = e.rel
        lib = vault.lib(e.library)
        # presence & shape
        for field_name in REQUIRED_FIELDS:
            value = meta.get(field_name)
            if value is None or value == "" or value == []:
                report.add("error", "MISSING_FIELD", where, f"missing frontmatter field: {field_name}")
        if meta.get("type") != lib.get("type"):
            report.add("error", "TYPE_MISMATCH", where,
                       f"type={meta.get('type')!r} but library '{e.library}' expects {lib.get('type')!r}")
        if not isinstance(meta.get("tags"), list):
            report.add("error", "TAGS_NOT_LIST", where, "tags must be a YAML inline list")
        if e.id in by_id:
            report.add("error", "DUPLICATE_ID", where, f"duplicate id {e.id}")
        else:
            by_id[e.id] = e
        if not e.path.name.startswith(e.id + "-") and e.path.stem != e.id:
            report.add("error", "ID_FILENAME", where, f"filename must start with '{e.id}-'")
        title_key = e.title.lower()
        titles.setdefault(title_key, []).append(e.id)
        for fname in ("created", "last_verified", "valid_from", "valid_to"):
            value = meta.get(fname)
            if value is not None and value != "" and not _is_date(value):
                report.add("error", "DATE_INVALID", where, f"{fname}={value!r} is not YYYY-MM-DD")
        conf = meta.get("confidence")
        if conf not in (None, "", "high", "medium", "low"):
            report.add("error", "CONFIDENCE_INVALID", where, "confidence must be high, medium or low")
        status = e.status
        if status not in ("active", "superseded", "archived"):
            report.add("error", "STATUS_INVALID", where, f"unknown status {status!r}")
        if status == "superseded":
            if not meta.get("superseded_by"):
                report.add("error", "SUPERSEDED_MISSING", where, "superseded entries need superseded_by")
            if not meta.get("valid_to"):
                report.add("error", "SUPERSEDED_MISSING", where, "superseded entries need valid_to")
        # markdown links
        body = _INLINE_RE.sub("", _FENCE_RE.sub("", e.body))
        for raw in _MD_LINK_RE.findall(body):
            if raw.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = unquote(raw.split("#", 1)[0])
            if not target:
                continue
            resolved = (e.path.parent / target).resolve()
            if not resolved.exists():
                report.add("error", "BROKEN_MDLINK", where, f"relative link target not found: {target}")
        # secrets & local paths
        _scan_text(e.path.read_text(encoding="utf-8", errors="ignore"), where, report)
        # freshness
        d = _parse_date(meta.get("last_verified"))
        if d is not None:
            age = (day - d).days
            if age > stale_days:
                report.add("warning", "STALE", where, f"last_verified is {age} days old (limit {stale_days})")
        # registration
        if e.library not in index_cache:
            idx = vault.lib_path(e.library) / "INDEX.md"
            index_cache[e.library] = idx.read_text(encoding="utf-8", errors="ignore") if idx.is_file() else ""
        if e.path.name not in index_cache[e.library]:
            report.add("error", "UNREGISTERED", where, f"not listed in {lib['path']}/INDEX.md")

    for title_key, ids in titles.items():
        if len(ids) > 1:
            report.add("warning", "DUPLICATE_TITLE", ",".join(ids), f"duplicate title: {title_key!r}")

    # cross-entry checks
    for e in entries:
        for target in _links_of(e):
            if target not in by_id:
                report.add("error", "BROKEN_LINK", e.rel, f"frontmatter link target not found: {target}")
        sb = e.meta.get("superseded_by")
        if sb and str(sb) not in by_id:
            report.add("error", "BROKEN_SUPERSEDED_BY", e.rel, f"superseded_by target not found: {sb}")

    # pending inbox is informational; items are still scanned because capture is schema-light
    inbox = vault.inbox_dir()
    pending_items = sorted(inbox.glob("INBOX-*.md")) if inbox.is_dir() else []
    pending = len(pending_items)
    report.counts["inbox_pending"] = pending
    for item in pending_items:
        rel = item.relative_to(vault.root).as_posix()
        _scan_text(item.read_text(encoding="utf-8", errors="ignore"), rel, report)
    if pending:
        report.add("info", "INBOX_PENDING", "inbox/", f"{pending} capture(s) awaiting triage")
    return report

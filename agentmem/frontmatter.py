"""Minimal YAML-subset frontmatter parser/writer (stdlib only)."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

_FM_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", re.S)
_KEY_RE = re.compile(r"^([A-Za-z0-9_\-]+)[ \t]*:[ \t]*(.*)$")

_ORDER = [
    "id", "title", "type", "tags", "created", "last_verified", "source",
    "confidence", "status", "valid_from", "valid_to", "superseded_by", "links",
]


def split_frontmatter(text: str) -> Tuple[Dict[str, Any], str]:
    """Return (metadata, body). Missing frontmatter yields ({}, original text)."""
    m = _FM_RE.match(text)
    if not m:
        return {}, text
    return parse_yaml_subset(m.group(1)), text[m.end():]


def _unquote(v: str) -> str:
    """Strip surrounding quotes and undo the escapes written by _fmt."""
    inner = v[1:-1]
    if v[0] == "'":
        return inner.replace("''", "'")
    out: List[str] = []
    i = 0
    while i < len(inner):
        ch = inner[i]
        if ch == "\\" and i + 1 < len(inner) and inner[i + 1] in ("\\", '"'):
            out.append(inner[i + 1])
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _split_inline_list(inner: str) -> List[str]:
    """Split a YAML inline list on commas that are outside quoted items."""
    parts: List[str] = []
    buf: List[str] = []
    quote: str | None = None
    i = 0
    while i < len(inner):
        ch = inner[i]
        if quote is not None:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < len(inner):
                buf.append(inner[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in ("'", '"') and not "".join(buf).strip():
            quote = ch
            buf.append(ch)
        elif ch == ",":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return [part.strip() for part in parts if part.strip()]


def _scalar(value: str) -> Any:
    v = value.strip()
    if v == "":
        return ""
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        return _unquote(v)
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        if not inner:
            return []
        return [_scalar(part) for part in _split_inline_list(inner)]
    low = v.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"-?[0-9]+", v):
        return int(v)
    return v


def parse_yaml_subset(text: str) -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.lstrip().startswith("- ") and current:
            value = _scalar(line.lstrip()[2:])
            if not isinstance(data.get(current), list):
                data[current] = []
            data[current].append(value)
            continue
        m = _KEY_RE.match(line)
        if m:
            current = m.group(1)
            raw_value = m.group(2).strip()
            data[current] = [] if raw_value == "" else _scalar(raw_value)
    return data


def _needs_quote(value: str) -> bool:
    if value == "":
        return True
    if value[0] in (" ", "-", "?", ":", "!", "&", "*", "#", "{", "}", "[", "]", ",", "|", ">", "@", "`", "'", '"', "%"):
        return True
    if value[-1] in (" ", ":"):
        return True
    if ": " in value or " #" in value or "\n" in value or "\t" in value:
        return True
    # inline-list syntax: a comma or bracket inside an item must be quoted
    if "," in value or "[" in value or "]" in value:
        return True
    return value.lower() in ("true", "false", "null", "~", "yes", "no")


def _fmt(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(_fmt(item) for item in value) + "]"
    s = str(value)
    if _needs_quote(s):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def dump_frontmatter(meta: Dict[str, Any], body: str) -> str:
    """Serialize metadata + body. Deterministic key order."""
    keys: List[str] = [k for k in _ORDER if k in meta]
    keys += [k for k in meta if k not in _ORDER]
    lines = ["---"]
    for key in keys:
        value = meta[key]
        if value is None or value == "":
            continue
        if isinstance(value, list) and not value:
            continue
        lines.append(f"{key}: {_fmt(value)}")
    lines.append("---")
    lines.append("")
    if not body.endswith("\n"):
        body += "\n"
    return "\n".join(lines) + body

#!/usr/bin/env python3
"""Check relative Markdown links and images point at files that exist."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "dist", "build"}
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_RE = re.compile(r"^```.*?^```", re.S | re.M)
INLINE_RE = re.compile(r"`[^`\n]*`")


def markdown_files():
    for path in sorted(ROOT.rglob("*.md")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        yield path


def main() -> int:
    checked = 0
    missing = []
    for path in markdown_files():
        text = INLINE_RE.sub("", FENCE_RE.sub("", path.read_text(encoding="utf-8", errors="ignore")))
        for raw in LINK_RE.findall(text):
            if raw.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = unquote(raw.split("#", 1)[0])
            if not target:
                continue
            checked += 1
            resolved = (path.parent / target).resolve()
            try:
                resolved.relative_to(ROOT)
            except ValueError:
                missing.append((path.relative_to(ROOT).as_posix(), raw, "escapes repo root"))
                continue
            if not resolved.exists():
                missing.append((path.relative_to(ROOT).as_posix(), raw, "not found"))
    for where, target, why in missing:
        print(f"{where} -> {target} ({why})")
    print(f"link check: {checked} relative link(s), {len(missing)} missing")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())

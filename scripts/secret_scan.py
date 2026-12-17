#!/usr/bin/env python3
"""Scan repository text files for credential-shaped strings and machine paths."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "dist", "build"}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip", ".gz", ".whl", ".pyc"}

PATTERNS = [
    ("github-token", re.compile("gh" + "p_[A-Za-z0-9]{20,}")),
    ("github-oauth", re.compile("gh" + "o_[A-Za-z0-9]{20,}")),
    ("github-pat", re.compile("github" + "_pat_[A-Za-z0-9_]{20,}")),
    ("api-key", re.compile("sk" + "-[A-Za-z0-9]{20,}")),
    ("aws-key", re.compile("AK" + "IA[0-9A-Z]{16}")),
    ("private-key", re.compile("BEGIN [A-Z ]+PRIVATE" + " KEY")),
    ("bearer", re.compile("Bear" + "er [A-Za-z0-9._-]{20,}")),
    ("local-path", re.compile("(?<![\\w.])/(?:" + "root|Users|sdcard|home" + ")/[A-Za-z0-9_./-]+")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("phone-cn", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("internal-ip", re.compile(r"(?<![\w.])(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?![\w.])")),
]


def iter_files():
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        if path == Path(__file__).resolve():
            continue
        yield path


def main() -> int:
    findings = []
    count = 0
    for path in iter_files():
        count += 1
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, pattern in PATTERNS:
                if pattern.search(line):
                    findings.append((path.relative_to(ROOT).as_posix(), lineno, name))
    for where, lineno, name in findings:
        print(f"{where}:{lineno}: {name}")
    print(f"secret scan: {count} files, {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

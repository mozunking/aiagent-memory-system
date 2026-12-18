# Technical Report — Governed Memory (3L8S)

Self-published technical report on a production single-user governed memory system
("Three Layers, Eight Stores"), with bilingual versions and matching PDFs:

| File | Language | Pages |
|---|---|---|
| `memgov-tr-2026-en.html` / `.pdf` | English | 16 |
| `memgov-tr-2026-zh.html` / `.pdf` | Chinese | 15 |
| `data/measure.py` / `data/measure.json` | Reproduction snapshot (measured 2026-12-17) | — |

Authors: Lei Liu · Zeming Liu (刘雷 · 刘泽明). Preprint, not peer-reviewed.
Numbers were measured on a single macOS workstation on 2026-12-17/18; see §8 of the
report for threats to validity. The report describes a personal on-device system and
is related to, but independent of, the `agentmem` Python package in this repository.

Regenerate PDFs (Chromium-family headless, A4):

```bash
edge --headless=new --no-pdf-header-footer \
  --print-to-pdf=memgov-tr-2026-en.pdf file://$PWD/memgov-tr-2026-en.html
```

"""Hybrid recall: field-weighted BM25 + CJK bigrams + recency + 1-hop graph expansion."""
from __future__ import annotations

import datetime as _dt
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from .vault import Entry, Vault, VaultError

_WORD_RE = re.compile(r"[a-z0-9_]+")
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")

# Optional, deterministic query expansion (off by default).
_SYNONYMS = {
    "revert": ["rollback"],
    "rollback": ["revert"],
    "documentation": ["docs"],
    "docs": ["documentation"],
    "brief": ["concise"],
    "concise": ["brief"],
    "cache": ["lockfile", "dependency"],
    "browser": ["playwright"],
    "deploy": ["release", "tag"],
    "postmortem": ["incident", "timeline"],
}


def expand_query(query: str) -> str:
    """Append synonyms for known query words; never replaces the original words."""
    q = (query or "").lower()
    extra = []
    for key, values in _SYNONYMS.items():
        if key in q:
            extra.extend(v for v in values if v.lower() not in q)
    return (query + " " + " ".join(dict.fromkeys(extra))).strip() if extra else query


def tokenize(text: str) -> List[str]:
    """Latin words + CJK characters and bigrams.

    Unigrams let a single-character query match; bigrams keep multi-character
    CJK matches precise. Both sides of the index/query use the same tokenizer.
    """
    text = (text or "").lower()
    tokens = _WORD_RE.findall(text)
    for run in _CJK_RE.findall(text):
        tokens.extend(list(run))
        if len(run) > 1:
            tokens.extend(run[i:i + 2] for i in range(len(run) - 1))
    return tokens


@dataclass
class Hit:
    entry: Entry
    score: float
    matched: List[str] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.entry.id,
            "title": self.entry.title,
            "library": self.entry.library,
            "status": self.entry.status,
            "path": self.entry.rel,
            "score": round(self.score, 4),
            "matched": self.matched,
            "reasons": self.reasons,
            "summary": self.entry.summary,
        }


def _parse_date(value: Any) -> Optional[_dt.date]:
    if not value:
        return None
    m = _DATE_RE.match(str(value))
    if not m:
        return None
    try:
        return _dt.date.fromisoformat(m.group(0))
    except ValueError:
        return None


def _field_tokens(entry: Entry) -> Counter:
    """Title x3, tags x2, id x1, body x1 — cheap field weighting without extra indexes."""
    c: Counter = Counter()
    c.update(tokenize(entry.title) * 3)
    for tag in entry.tags:
        c.update(tokenize(tag) * 2)
    # frontmatter name/description are high-signal for skills and role cards
    for key in ("name", "description"):
        value = entry.meta.get(key)
        if value:
            c.update(tokenize(str(value)) * 2)
    c.update(tokenize(entry.id))
    # path tokens help entries whose library/skill name is part of the path
    c.update(tokenize(entry.rel.replace("/", " ").replace("-", " ")))
    c.update(tokenize(entry.body))
    return c


def _links_of(entry: Entry) -> List[str]:
    value = entry.meta.get("links")
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if isinstance(value, str) and value.strip():
        return [x.strip() for x in value.split(",") if x.strip()]
    return []


def search(vault: Vault, query: str, k: int = 8, library: Optional[str] = None,
           include_all: bool = False, today: Optional[_dt.date] = None,
           expand: bool = False) -> List[Hit]:
    if expand:
        expanded = expand_query(query)
        if expanded != query:
            base = search(vault, query, k=max(k * 4, k + 20), library=library,
                          include_all=include_all, today=today)
            more = search(vault, expanded, k=max(k * 4, k + 20), library=library,
                          include_all=include_all, today=today)
            by_rel = {h.entry.rel: h for h in base}
            for h in more:
                if h.entry.rel in by_rel:
                    by_rel[h.entry.rel].score += h.score * 0.30
                else:
                    h.score *= 0.50
                    base.append(h)
            base.sort(key=lambda h: (-h.score, h.entry.id, h.entry.rel))
            return base[:max(1, k)]
    q_terms = tokenize(query)
    if not q_terms:
        raise VaultError("query has no searchable terms")
    q_set = list(dict.fromkeys(q_terms))
    entries = vault.iter_entries(library=library, include_resident=True)
    docs: List[Entry] = []
    for e in entries:
        if e.resident:
            docs.append(e)
        elif include_all or e.status == "active":
            docs.append(e)
    if not docs:
        return []

    counters = [_field_tokens(e) for e in docs]
    title_sets = [set(tokenize(e.title)) for e in docs]
    tag_sets = [set(tokenize(" ".join(e.tags))) for e in docs]
    q_size = len(q_set)
    lengths = [sum(c.values()) or 1 for c in counters]
    avgdl = sum(lengths) / len(lengths)
    n_docs = len(docs)
    df: Counter = Counter()
    for c in counters:
        for term in q_set:
            if c.get(term, 0):
                df[term] += 1
    k1, b = 1.5, 0.75
    day = today or _dt.date.today()

    scores: List[float] = []
    matched_terms: List[List[str]] = []
    for c, dl in zip(counters, lengths):
        score = 0.0
        matched = []
        for term in q_set:
            tf = c.get(term, 0)
            if not tf:
                continue
            matched.append(term)
            idf = math.log(1.0 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
            score += idf * (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / avgdl))
        # mild recency preference; facts do not vanish just because they are old
        d = _parse_date(docs[len(scores)].meta.get("last_verified")) or _parse_date(docs[len(scores)].meta.get("created"))
        if score > 0 and d is not None:
            age = max((day - d).days, 0)
            score *= 0.85 + 0.15 * math.exp(-age / 365.0)
        scores.append(score)
        matched_terms.append(matched)

    # field coverage nudge: a title covering more query terms is usually the target
    for i, e in enumerate(docs):
        if scores[i] <= 0:
            continue
        title_cov = len(set(q_set) & title_sets[i]) / q_size
        tag_cov = len(set(q_set) & tag_sets[i]) / q_size
        scores[i] *= 1.0 + 0.45 * title_cov + 0.15 * tag_cov

    # confidence nudge
    conf_weight = {"high": 1.05, "medium": 1.0, "low": 0.95}
    for i, e in enumerate(docs):
        scores[i] *= conf_weight.get(str(e.meta.get("confidence", "medium")), 1.0)

    # 1-hop graph expansion from the strongest seed hits
    index = {e.id: i for i, e in enumerate(docs)}
    seeds = sorted(range(len(docs)), key=lambda i: scores[i], reverse=True)[:20]
    graph_bonus: Dict[int, float] = {}
    graph_from: Dict[int, List[str]] = {}
    for i in seeds:
        if scores[i] <= 0:
            continue
        for target in _links_of(docs[i]):
            j = index.get(target)
            if j is None or j == i:
                continue
            bonus = scores[i] * 0.20
            graph_bonus[j] = max(graph_bonus.get(j, 0.0), bonus)
            graph_from.setdefault(j, []).append(docs[i].id)
    for j, bonus in graph_bonus.items():
        scores[j] += bonus

    hits: List[Hit] = []
    for i, e in enumerate(docs):
        if scores[i] <= 0:
            continue
        reasons: List[str] = []
        if matched_terms[i]:
            reasons.append("bm25:" + ",".join(matched_terms[i][:8]))
        if i in graph_from:
            reasons.append("graph<-" + ",".join(sorted(set(graph_from[i]))))
        hits.append(Hit(entry=e, score=scores[i], matched=matched_terms[i], reasons=reasons))
    hits.sort(key=lambda h: (-h.score, h.entry.id))
    return hits[:max(1, k)]

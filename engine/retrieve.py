"""Local retrieval: heading-based chunks + BM25 + dictionary query expansion. No provider calls.

Why BM25 and not embeddings: the KB is 25 short documents with very specific
vocabulary (plan names, branch names, prices). Lexical match is strong there, costs
nothing per message, and can be inspected. Romanized Nepali, its weak spot, is
handled by an explicit expansion dictionary whose effect we measure
(eval/retrieval_eval.py) rather than assume.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

from engine.schemas import Chunk, RetrievalResult

ROOT = Path(__file__).resolve().parent.parent
EXPANSIONS = {k: v for k, v in json.loads((Path(__file__).parent / "expansions.json").read_text(encoding="utf-8")).items()
              if not k.startswith("_")}


# ---------------------------------------------------------------- chunking

def _is_table_row(line: str) -> bool:
    return line.strip().startswith("|")


def _split_section(prefix: str, lines: list[str]) -> list[str]:
    """Prose stays together; each table row becomes its own chunk carrying the header.

    Why per row: in 04-membership-pricing.md the price you need is one row of a wide
    table, and a whole-table chunk ranks every plan equally. Keeping the header on
    each row keeps the column meaning ("Monthly", "12 months") attached to the number.
    """
    out, prose, i = [], [], 0
    while i < len(lines):
        if _is_table_row(lines[i]):
            table = []
            while i < len(lines) and _is_table_row(lines[i]):
                table.append(lines[i])
                i += 1
            header, rows = table[:2], table[2:]
            out += [f"{prefix}\n" + "\n".join(header + [row]) for row in rows]
        else:
            prose.append(lines[i])
            i += 1
    text = "\n".join(prose).strip()
    if text:
        out.insert(0, f"{prefix}\n{text}")
    return out


def chunk_document(name: str, text: str) -> list[Chunk]:
    """One chunk per '## ' section (title prefixed), table rows split out; text before
    the first section is its own chunk. Docs without sections stay whole."""
    lines = text.splitlines()
    title = lines[0].lstrip("# ").strip() if lines and lines[0].startswith("# ") else name
    sections, current, heading = [], [], title
    for line in lines[1:]:
        if line.startswith("## "):
            sections.append((heading, current))
            heading, current = f"{title} > {line[3:].strip()}", []
        else:
            current.append(line)
    sections.append((heading, current))
    texts = [t for head, body in sections for t in _split_section(f"# {head}", body)]
    return [Chunk(id=f"{name}#{i}", doc=name, text=t) for i, t in enumerate(texts)]


def load_chunks(kb_dir: Path = ROOT / "kb") -> list[Chunk]:
    return [c for p in sorted(kb_dir.glob("*.md")) for c in chunk_document(p.name, p.read_text(encoding="utf-8"))]


# ---------------------------------------------------------------- tokenising

_TOKEN = re.compile(r"[a-z0-9]+|[ऀ-ॣ०-९ॱ-ॿ]+")
# Nepali postpositions glue onto the noun ("शाखामा" = "in the branch"). Stripping them
# lets "शाखामा" match "शाखा". Longest first so "देखि" wins over "को".
_NE_SUFFIXES = sorted(["मा", "को", "का", "की", "ले", "लाई", "बाट", "सम्म", "देखि", "हरू", "हरूको", "भन्दा"], key=len, reverse=True)


def tokenize(text: str) -> list[str]:
    out = []
    for tok in _TOKEN.findall(text.lower()):
        out.append(tok)
        for suffix in _NE_SUFFIXES:
            if tok.endswith(suffix) and len(tok) > len(suffix) + 1:
                out.append(tok[: -len(suffix)])
                break
    return out


def expand(tokens: list[str]) -> list[str]:
    extra = [t for tok in tokens if tok in EXPANSIONS for t in tokenize(EXPANSIONS[tok])]
    return tokens + extra


# ---------------------------------------------------------------- BM25

class BM25:
    """Okapi BM25 with the non-negative idf variant (log(1 + ...)), so very common
    terms cannot push a score below zero. k1/b are the usual defaults."""

    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.docs, self.k1, self.b = [Counter(d) for d in docs], k1, b
        self.lengths = [len(d) for d in docs]
        self.avg = sum(self.lengths) / len(docs)
        df = Counter(t for d in self.docs for t in d)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for doc, length in zip(self.docs, self.lengths):
            norm = self.k1 * (1 - self.b + self.b * length / self.avg)
            out.append(sum(self.idf.get(t, 0.0) * doc[t] * (self.k1 + 1) / (doc[t] + norm)
                           for t in query if t in doc))
        return out


class Retriever:
    def __init__(self, chunks: list[Chunk] | None = None, use_expansion: bool = True) -> None:
        self.chunks = chunks or load_chunks()
        self.use_expansion = use_expansion
        self.bm25 = BM25([tokenize(c.text) for c in self.chunks])

    def search(self, query: str, k: int = 5) -> RetrievalResult:
        tokens = tokenize(query)
        if self.use_expansion:
            tokens = expand(tokens)
        scored = sorted(zip(self.chunks, self.bm25.scores(tokens)), key=lambda x: -x[1])
        top = [(c, round(s, 3)) for c, s in scored[:k] if s > 0]
        return RetrievalResult(chunks=[c for c, _ in top], scores=[s for _, s in top])

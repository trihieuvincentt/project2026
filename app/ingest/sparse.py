"""Sparse vector tokenizers for Vietnamese (pyvi) and English (Unicode-aware).

Ingest and query share these functions so term IDs always match.
"""
from __future__ import annotations

import re
import uuid
import unicodedata
from functools import lru_cache
from pathlib import Path

from pyvi import ViTokenizer
from qdrant_client.models import SparseVector

from pyvi import ViTokenizer
from qdrant_client.models import SparseVector

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Match Unicode words, keeping intra-word hyphens so identifiers like
# "API-v2" survive as one token. Underscores (pyvi compounds) kept too.
_WORD_RE = re.compile(r"[\w-]+", re.UNICODE)

# Namespaces keep en/vi term IDs from colliding.
_VI_NS = "sparse-vi"
_EN_NS = "sparse-en"


@lru_cache(maxsize=1)
def _load_stopwords(name: str) -> frozenset[str]:
    path = _DATA_DIR / name
    if not path.exists():
        return frozenset()
    lines = path.read_text(encoding="utf-8").splitlines()
    return frozenset(ln.strip().lower() for ln in lines if ln.strip())


def _strip_accents(token: str) -> str:
    """Remove Vietnamese diacritics: 'hóa' -> 'hoa'."""
    nfd = unicodedata.normalize("NFD", token)
    without = "".join(ch for ch in nfd if not unicodedata.combining(ch))
    # đ/Đ survive NFD decomposition — map them explicitly.
    return without.replace("đ", "d").replace("Đ", "D")


def tokenize_vi(text: str) -> list[str]:
    """Vietnamese tokens: pyvi segmentation, lowercased, stopwords removed.

    Each token also yields its accent-stripped variant so accentless queries
    ('hoa hoc') hit the same sparse terms as accented text ('hóa học').
    pyvi compounds ('tìm_kiếm') additionally contribute their parts
    ('tìm', 'kiếm') so space-separated accentless queries match.
    """
    if not text.strip():
        return []
    segmented = ViTokenizer.tokenize(text)
    raw = [t.lower() for t in _WORD_RE.findall(segmented)]
    stopwords = _load_stopwords("vietnamese_stopwords.txt")
    tokens: list[str] = []

    def add(token: str) -> None:
        if token in stopwords:
            return
        tokens.append(token)
        stripped = _strip_accents(token)
        if stripped != token and stripped not in stopwords:
            tokens.append(stripped)

    for tok in raw:
        add(tok)
        if "_" in tok:
            for part in tok.split("_"):
                add(part)
    return tokens


def tokenize_en(text: str) -> list[str]:
    """English tokens: lowercase Unicode words, hyphenated identifiers kept,
    English stopwords removed. No Vietnamese segmentation involved."""
    if not text.strip():
        return []
    raw = [t.lower() for t in _WORD_RE.findall(text)]
    stopwords = _load_stopwords("english_stopwords.txt")
    return [t for t in raw if t not in stopwords and not t.isdigit()]


def _term_id(namespace: str, term: str) -> int:
    """Stable positive integer ID for (namespace, term), collision-safe.

    Uses UUID5 truncated to 31 bits; probe-linearizes in the astronomically
    unlikely collision between distinct terms of the same namespace.
    """
    base = int(uuid.uuid5(uuid.NAMESPACE_URL, f"{namespace}:{term}")) & 0x7FFFFFFF
    probe = base
    while probe in _seen_ids():
        other = _id_owner(probe)
        if other == f"{namespace}:{term}":
            break
        probe = (probe + 1) & 0x7FFFFFFF
    _register(probe, f"{namespace}:{term}")
    return probe


_seen: dict[int, str] = {}


def _seen_ids() -> set[int]:
    return set(_seen)


def _id_owner(probe: int) -> str:
    return _seen.get(probe, "")


def _register(probe: int, owner: str) -> None:
    _seen.setdefault(probe, owner)


def _vectorize(tokens: list[str], namespace: str) -> SparseVector:
    weights: dict[int, float] = {}
    for tok in tokens:
        idx = _term_id(namespace, tok)
        weights[idx] = weights.get(idx, 0.0) + 1.0
    indices = sorted(weights)
    return SparseVector(indices=indices, values=[weights[i] for i in indices])


def to_sparse_vector(text: str, language: str) -> SparseVector:
    """Build a Qdrant SparseVector from text using the language's tokenizer.

    language 'vi' -> Vietnamese segmentation; 'en'/'unknown' -> English
    Unicode tokenizer (unknown never drops tokens it cannot classify).
    """
    if language == "vi":
        return _vectorize(tokenize_vi(text), _VI_NS)
    return _vectorize(tokenize_en(text), _EN_NS)

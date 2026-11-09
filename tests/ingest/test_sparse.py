"""Tests for Vietnamese/English sparse tokenizers and vector mapping."""
from __future__ import annotations

from qdrant_client.models import SparseVector

from app.ingest.sparse import to_sparse_vector, tokenize_en, tokenize_vi


def test_vi_segmentation_keeps_compounds() -> None:
    tokens = tokenize_vi("Tìm kiếm lai kết hợp dense và sparse")
    assert "tìm_kiếm" in tokens


def test_en_lowercases_and_preserves_identifiers() -> None:
    tokens = tokenize_en("The API-v2 supports Unicode text!")
    assert "api-v2" in tokens
    assert "supports" in tokens
    assert "THE" not in tokens and "the" not in tokens


def test_stopword_removal_is_language_specific() -> None:
    # English stopword dropped in EN path
    assert "the" not in tokenize_en("the fox")
    # Vietnamese stopword dropped in VI path, but kept as a token in EN path
    assert "của" not in tokenize_vi("hợp chất của carbon")
    assert "của" in tokenize_en("của carbon")


def test_vi_accentless_shares_tokens_with_accented() -> None:
    """'hoa hoc' (no diacritics) and 'hóa học' must share sparse token IDs."""
    accented = to_sparse_vector("hóa học hữu cơ", "vi")
    plain = to_sparse_vector("hoa hoc huu co", "vi")

    accented_terms = set(accented.indices)
    plain_terms = set(plain.indices)
    assert accented_terms & plain_terms, "accent-stripped variants must overlap"


def test_unknown_language_uses_en_tokenizer() -> None:
    tokens = tokenize_en("!!!")
    assert tokens == []
    vec = to_sparse_vector("!!!", "unknown")
    assert vec.indices == [] and vec.values == []


def test_empty_input_returns_empty_vector() -> None:
    vec = to_sparse_vector("", "vi")
    assert isinstance(vec, SparseVector)
    assert vec.indices == [] and vec.values == []


def test_sparse_vector_shape_consistent() -> None:
    vec = to_sparse_vector("Tìm kiếm lai", "vi")
    assert len(vec.indices) == len(vec.values)
    assert len(vec.indices) == len(set(vec.indices))  # unique indices
    assert all(i > 0 for i in vec.indices)  # positive IDs
    assert all(v > 0 for v in vec.values)


def test_same_text_same_vector_deterministic() -> None:
    a = to_sparse_vector("Syllabus học phần", "vi")
    b = to_sparse_vector("Syllabus học phần", "vi")
    assert a.indices == b.indices
    assert a.values == b.values

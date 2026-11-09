"""Tests for Vietnamese/English language detection edge cases (fix pass)."""
from __future__ import annotations

import pytest

from app.ingest.chunk import detect_language


@pytest.mark.parametrize(
    "text",
    [
        "hệ thống",        # ê family (was misclassified 'en')
        "kết thúc",        # ế family
        "thức ăn",         # ức
        "thống kê",        # ố family
        "mức độ",          # ứ family
        "đường",           # ư + đ base
        "hóa học hữu cơ",  # tone marks over a/o
    ],
)
def test_common_vietnamese_words_detected_as_vi(text: str) -> None:
    assert detect_language(text) == "vi"


@pytest.mark.parametrize(
    "text",
    [
        "The quick brown fox",
        "hybrid retrieval systems",
        "12345 !!!",
        "",
    ],
)
def test_non_vietnamese_not_detected_as_vi(text: str) -> None:
    assert detect_language(text) != "vi"


def test_accentless_query_shares_sparse_terms_with_accented_doc() -> None:
    """'he thong' (ASCII) must reach the same sparse terms as 'hệ thống'."""
    from app.ingest.sparse import to_sparse_vector

    accented_doc = to_sparse_vector("hệ thống", "vi")
    plain_query = to_sparse_vector("he thong", "vi")

    assert set(accented_doc.indices) & set(plain_query.indices), (
        "accentless and accented forms must share sparse term IDs"
    )

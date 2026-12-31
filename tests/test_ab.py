from collections import Counter

import pytest

from app.ab import variant_for

V, SPLIT = ["v1", "v2"], [50, 50]


def test_same_unit_always_gets_same_variant():
    assert len({variant_for("acme", "rag-answer-exp1", V, SPLIT) for _ in range(20)}) == 1


def test_split_is_roughly_respected():
    counts = Counter(variant_for(f"tenant-{i}", "rag-answer-exp1", V, [90, 10]) for i in range(5000))
    assert 0.87 < counts["v1"] / 5000 < 0.93


def test_zero_percent_variant_never_assigned():
    assert {variant_for(f"t{i}", "exp", V, [100, 0]) for i in range(500)} == {"v1"}


def test_bad_split_rejected():
    with pytest.raises(ValueError):
        variant_for("acme", "exp", V, [60, 60])

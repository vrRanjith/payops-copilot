import math

import pytest

from app.evals.retrieval_metrics import dedupe, ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank

RETRIEVED = ["x.md", "a.md", "y.md", "b.md", "z.md"]   # relevant ones at ranks 2 and 4
RELEVANT = {"a.md", "b.md"}


def test_dedupe_keeps_first_occurrence_in_order():
    assert dedupe(["a", "b", "a", "c", "b"]) == ["a", "b", "c"]


def test_recall():
    assert recall_at_k(RETRIEVED, RELEVANT, k=5) == 1.0
    assert recall_at_k(RETRIEVED, RELEVANT, k=3) == 0.5
    assert recall_at_k(RETRIEVED, RELEVANT, k=1) == 0.0


def test_precision():
    assert precision_at_k(RETRIEVED, RELEVANT, k=5) == pytest.approx(2 / 5)
    assert precision_at_k(RETRIEVED, RELEVANT, k=2) == pytest.approx(1 / 2)
    assert precision_at_k(["a.md"], RELEVANT, k=5) == pytest.approx(1 / 5)  # fewer results still divides by k


def test_reciprocal_rank():
    assert reciprocal_rank(RETRIEVED, RELEVANT) == pytest.approx(1 / 2)
    assert reciprocal_rank(["a.md"], RELEVANT) == 1.0
    assert reciprocal_rank(["x.md"], RELEVANT) == 0.0


def test_ndcg():
    assert ndcg_at_k(["a.md", "b.md", "x.md"], RELEVANT, k=3) == pytest.approx(1.0)   # perfect order
    expected = (1 / math.log2(3) + 1 / math.log2(5)) / (1 + 1 / math.log2(3))
    assert ndcg_at_k(RETRIEVED, RELEVANT, k=5) == pytest.approx(expected)
    assert ndcg_at_k(["x.md", "y.md"], RELEVANT, k=2) == 0.0


def test_ndcg_rewards_higher_ranks():
    assert ndcg_at_k(["a.md", "x.md"], {"a.md"}, k=2) > ndcg_at_k(["x.md", "a.md"], {"a.md"}, k=2)
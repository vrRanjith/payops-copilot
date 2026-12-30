import math
import pytest

from app.evals.calibration import agreement, confusion, tnr, tpr

HUMAN = [True, True, True, True, False, False]
JUDGE = [True, True, True, False, True, False]

def test_confusion_counts():
    assert confusion(HUMAN, JUDGE) == {"tp": 3, "fn": 1, "fp": 1, "tn": 1}

def test_rates():
    c = confusion(HUMAN, JUDGE)
    assert tpr(c) == pytest.approx(3 / 4)
    assert tnr(c) == pytest.approx(1 / 2)
    assert agreement(c) == pytest.approx(4 / 6)


def test_always_pass_judge_looks_good_on_agreement_but_tnr_exposes_it():
    human = [True] * 9 + [False]
    c = confusion(human, [True] * 10)
    assert agreement(c) == pytest.approx(0.9) # looks greate but never catches the bad ones
    assert tnr(c) == 0.0 


def test_rate_with_no_negatives_is_nan():
    assert math.isnan(tnr(confusion([True, True], [True, False])))

def test_length_mismatch_raises():
    with pytest.raises(ValueError):
        confusion([True], [True, False])

        
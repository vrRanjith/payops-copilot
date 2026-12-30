from app.evals.gate import check_regressions, check_thresholds

RULES = {"faithfulness_rate": {"min": 0.85}, "false_refusal_rate": {"max": 0.15}}


def test_all_inside_limits_passes():
    assert check_thresholds({"faithfulness_rate": 0.9, "false_refusal_rate": 0.1}, RULES) == []


def test_boundary_values_pass():
    assert check_thresholds({"faithfulness_rate": 0.85, "false_refusal_rate": 0.15}, RULES) == []


def test_below_min_and_above_max_fail():
    failures = check_thresholds({"faithfulness_rate": 0.7, "false_refusal_rate": 0.3}, RULES)
    assert len(failures) == 2


def test_missing_metric_fails():
    failures = check_thresholds({"faithfulness_rate": 0.9}, RULES)
    assert failures == ["false_refusal_rate: missing from the report"]


def test_none_metric_fails():
    assert check_thresholds({"faithfulness_rate": None, "false_refusal_rate": 0.1}, RULES)


def test_regression_direction_aware():
    baseline = {"faithfulness_rate": 0.95, "false_refusal_rate": 0.05}
    # faithfulness dropped 0.10 (bad), false refusals rose 0.10 (bad)
    now = {"faithfulness_rate": 0.85, "false_refusal_rate": 0.15}
    assert len(check_regressions(now, baseline, RULES, max_drop=0.05)) == 2
    # improvements are never regressions
    better = {"faithfulness_rate": 1.0, "false_refusal_rate": 0.0}
    assert check_regressions(better, baseline, RULES, max_drop=0.05) == []


def test_small_drop_within_tolerance_passes():
    assert check_regressions({"faithfulness_rate": 0.92}, {"faithfulness_rate": 0.95},
                             {"faithfulness_rate": {"min": 0.85}}, max_drop=0.05) == []

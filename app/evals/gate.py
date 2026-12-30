def check_thresholds(metrics: dict[str, float | None], rules: dict[str, dict]) -> list[str]:
    """Every metric must be inside its floor (min) / ceiling (max). A missing metric is a failure:
    silently skipping a check is how broken gates pass."""
    failures = []
    for name, rule in rules.items():
        value = metrics.get(name)
        if value is None:
            failures.append(f"{name}: missing from the report")
            continue
        if "min" in rule and value < rule["min"]:
            failures.append(f"{name}: {value:.3f} is below the minimum {rule['min']}")
        if "max" in rule and value > rule["max"]:
            failures.append(f"{name}: {value:.3f} is above the maximum {rule['max']}")
    return failures


def check_regressions(metrics: dict[str, float | None], baseline: dict[str, float | None],
                      rules: dict[str, dict], max_drop: float) -> list[str]:
    """Compare with the last accepted run. 'Worse' depends on direction: for a min-rule metric
    (higher is better) worse means lower; for a max-rule metric (lower is better) worse means higher."""
    failures = []
    for name, rule in rules.items():
        now, before = metrics.get(name), baseline.get(name)
        if now is None or before is None:
            continue  # check_thresholds already reports missing metrics
        worse_by = (before - now) if "min" in rule else (now - before)
        if worse_by > max_drop:
            failures.append(f"{name}: {before:.3f} -> {now:.3f} (worse by {worse_by:.3f}, allowed {max_drop})")
    return failures

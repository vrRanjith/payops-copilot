"""A/B testing prompt versions: assign each unit (here: a tenant) to a variant, deterministically."""
import hashlib


def variant_for(unit_id: str, experiment: str, variants: list[str], split: list[int]) -> str:
    """Same unit + same experiment -> always the same variant (no flip-flopping between requests),
    and a new experiment name reshuffles everyone. split = percentages, e.g. [50, 50] or [90, 10]."""
    if sum(split) != 100 or len(split) != len(variants):
        raise ValueError("split must have one percentage per variant and add up to 100")
    bucket = int(hashlib.sha256(f"{experiment}:{unit_id}".encode()).hexdigest(), 16) % 100   # 0..99
    upper = 0
    for name, pct in zip(variants, split):
        upper += pct
        if bucket < upper:
            return name
    return variants[-1]

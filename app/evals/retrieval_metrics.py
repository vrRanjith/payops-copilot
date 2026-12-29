import math


def dedupe(retrieved: list[str]) -> list[str]:
    """Keep the first occurrence of each source, in order. Our labels are per FILE, so 3 chunks from
    the right file must count once, not 3 times (that would inflate precision)."""
    seen: set[str] = set()
    out = []
    for s in retrieved:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """What fraction of the relevant sources appear in the top k?"""
    if not relevant:
        return 0.0
    return len(set(retrieved[:k]) & relevant) / len(relevant)


def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """What fraction of the top k results are relevant? Divides by k, even if fewer came back."""
    return sum(1 for s in retrieved[:k] if s in relevant) / k


def reciprocal_rank(retrieved: list[str], relevant: set[str]) -> float:
    """1 / rank of the FIRST relevant result; 0 if none. Averaged over questions, this is MRR."""
    for rank, s in enumerate(retrieved, 1):
        if s in relevant:
            return 1 / rank
    return 0.0


def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Normalized Discounted Cumulative Gain (binary relevance).
    DCG:  each relevant result at rank r adds 1 / log2(r + 1)  -> rank 1 adds 1.0, rank 2 adds 0.63, rank 3 adds 0.5
    IDCG: the DCG of the perfect ranking (all relevant results first).  nDCG = DCG / IDCG, between 0 and 1."""
    dcg = sum(1 / math.log2(rank + 1) for rank, s in enumerate(retrieved[:k], 1) if s in relevant)
    ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(len(relevant), k) + 1))
    return dcg / ideal if ideal else 0.0
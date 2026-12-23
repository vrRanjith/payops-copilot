from dataclasses import replace

from app.gateway import default_router
from app.rag.retrieve import Hit, search

MULTI_QUERY_SYSTEM = (
    "You rewrite a user's question into alternative search queries for a payments documentation search engine. "
    "Write exactly 3 queries, one per line, no numbering, no extra text. Vary the wording: use the technical terms "
    "a payments engineer would use, and also the plain words a support agent would use."
)

_router = default_router()


def rrf_fuse(result_lists: list[list[Hit]], k: int = 60, top: int = 5) -> list[Hit]:
    """Reciprocal Rank Fusion: score(doc) = sum over lists of 1 / (k + rank). Uses ranks, not raw scores,
    so lists with incomparable scores (cosine vs BM25, or different queries) can be merged fairly."""
    scores: dict[str, float] = {}
    first_seen: dict[str, Hit] = {}
    for hits in result_lists:
        for rank, h in enumerate(hits, 1):
            scores[h.id] = scores.get(h.id, 0.0) + 1.0 / (k + rank)
            first_seen.setdefault(h.id, h)
    best = sorted(scores, key=scores.get, reverse=True)[:top]
    return [replace(first_seen[i], score=round(scores[i], 4)) for i in best]


def rewrite_queries(question: str) -> list[str]:
    text = _router.complete(MULTI_QUERY_SYSTEM, question, max_tokens=2000).text
    rewrites = [line.strip(" -•\t") for line in text.splitlines() if line.strip()]
    return rewrites[:3]


def multi_query_search(question: str, tenant_id: str, k: int = 5) -> list[Hit]:
    """Search with the original question + 3 LLM rewrites, then fuse the 4 result lists with RRF."""
    queries = [question] + rewrite_queries(question)
    return rrf_fuse([search(q, tenant_id, mode="hybrid", k=10) for q in queries], top=k)

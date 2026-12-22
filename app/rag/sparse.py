from functools import cache

from fastembed import SparseTextEmbedding
from qdrant_client import models


@cache  # load the model once per process (it's ~10 MB, downloaded on first use)
def _bm25() -> SparseTextEmbedding:
    return SparseTextEmbedding(model_name="Qdrant/bm25")


def _to_qdrant(embedding) -> models.SparseVector:
    return models.SparseVector(indices=embedding.indices.tolist(), values=embedding.values.tolist())


def sparse_documents(texts: list[str]) -> list[models.SparseVector]:
    """Document side of BM25: term frequencies, normalized by document length."""
    return [_to_qdrant(e) for e in _bm25().embed(texts)]


def sparse_query(text: str) -> models.SparseVector:
    """Query side of BM25: each query term gets weight 1. Qdrant applies IDF (modifier=IDF)."""
    return _to_qdrant(next(iter(_bm25().query_embed(text))))

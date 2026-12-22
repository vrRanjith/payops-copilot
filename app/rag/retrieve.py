from dataclasses import dataclass
from functools import cache

from fastembed.rerank.cross_encoder import TextCrossEncoder
from qdrant_client import models

from app.rag import settings
from app.rag.sparse import sparse_query
from app.rag.store import get_client, get_embedder

RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"


@dataclass
class Hit:
    id: str
    score: float
    tenant_id: str
    source: str
    heading_path: str
    text: str


@cache
def _reranker() -> TextCrossEncoder:
    return TextCrossEncoder(model_name=RERANK_MODEL)


def tenant_filter(tenant_id: str) -> models.Filter:
    """A tenant sees its own docs plus public docs. Never anything else."""
    return models.Filter(must=[
        models.FieldCondition(key="tenant_id", match=models.MatchAny(any=[tenant_id, "public"]))
    ])


def _to_hits(points) -> list[Hit]:
    return [Hit(str(p.id), p.score, p.payload["tenant_id"], p.payload["source"],
                p.payload["heading_path"], p.payload["text"]) for p in points]


def search(query: str, tenant_id: str, mode: str = "hybrid", k: int = 5, candidates: int = 20,
           rerank: bool = False, mmr: bool = False, collection: str = settings.COLLECTION) -> list[Hit]:
    """mode: dense | sparse | hybrid.  rerank: fetch `candidates`, re-score with a cross-encoder, keep k.
    mmr: dense search that trades a little relevance for diversity (fewer near-duplicate chunks)."""
    client = get_client()
    flt = tenant_filter(tenant_id)
    limit = candidates if rerank else k

    if mmr:
        query_vector = get_embedder().embed_query(query)
        res = client.query_points(
            collection, using="dense", query_filter=flt, limit=limit, with_payload=True,
            query=models.NearestQuery(nearest=query_vector, mmr=models.Mmr(diversity=0.5, candidates_limit=candidates)),
        )
    elif mode == "dense":
        res = client.query_points(collection, query=get_embedder().embed_query(query), using="dense",
                                  query_filter=flt, limit=limit, with_payload=True)
    elif mode == "sparse":
        res = client.query_points(collection, query=sparse_query(query), using="bm25",
                                  query_filter=flt, limit=limit, with_payload=True)
    elif mode == "hybrid":
        res = client.query_points(
            collection,
            prefetch=[
                models.Prefetch(query=get_embedder().embed_query(query), using="dense", filter=flt, limit=candidates),
                models.Prefetch(query=sparse_query(query), using="bm25", filter=flt, limit=candidates),
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            limit=limit, with_payload=True,
        )
    else:
        raise ValueError(f"unknown mode {mode!r}")

    hits = _to_hits(res.points)
    if rerank and hits:
        scores = list(_reranker().rerank(query, [f"{h.heading_path}\n{h.text}" for h in hits]))
        for h, s in zip(hits, scores):
            h.score = float(s)
        hits.sort(key=lambda h: h.score, reverse=True)
    return hits[:k]

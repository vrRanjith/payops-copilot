from dataclasses import dataclass

from qdrant_client import models

from app.rag import settings
from app.rag.sparse import sparse_query
from app.rag.store import get_client, get_embedder


@dataclass
class Hit:
    id: str
    score: float
    tenant_id: str
    source: str
    heading_path: str
    text: str


def tenant_filter(tenant_id: str) -> models.Filter:
    """A tenant sees its own docs plus public docs. Never anything else (Day 11 proves it with tests)."""
    return models.Filter(must=[
        models.FieldCondition(key="tenant_id", match=models.MatchAny(any=[tenant_id, "public"]))
    ])


def _to_hits(points) -> list[Hit]:
    return [Hit(str(p.id), p.score, p.payload["tenant_id"], p.payload["source"],
                p.payload["heading_path"], p.payload["text"]) for p in points]


def search(query: str, tenant_id: str, mode: str = "hybrid", k: int = 5, candidates: int = 20,
           collection: str = settings.COLLECTION) -> list[Hit]:
    """mode: dense (meaning) | sparse (BM25 keywords) | hybrid (both, fused with RRF)."""
    client = get_client()
    flt = tenant_filter(tenant_id)

    if mode == "dense":
        res = client.query_points(collection, query=get_embedder().embed_query(query), using="dense",
                                  query_filter=flt, limit=k, with_payload=True)
    elif mode == "sparse":
        res = client.query_points(collection, query=sparse_query(query), using="bm25",
                                  query_filter=flt, limit=k, with_payload=True)
    elif mode == "hybrid":
        # Two searches run inside Qdrant (prefetch), each returning `candidates` results,
        # then RRF merges the two ranked lists into one.
        res = client.query_points(
            collection,
            prefetch=[
                models.Prefetch(query=get_embedder().embed_query(query), using="dense", filter=flt, limit=candidates),
                models.Prefetch(query=sparse_query(query), using="bm25", filter=flt, limit=candidates),
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            limit=k, with_payload=True,
        )
    else:
        raise ValueError(f"unknown mode {mode!r}")
    return _to_hits(res.points)

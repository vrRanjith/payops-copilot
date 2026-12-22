from dataclasses import dataclass

from qdrant_client import models

from app.rag import settings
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


def search(query: str, tenant_id: str, k: int = 5, collection: str = settings.COLLECTION) -> list[Hit]:
    """Dense (semantic) search: embed the query, return the k nearest chunks this tenant may see."""
    res = get_client().query_points(
        collection,
        query=get_embedder().embed_query(query),
        using="dense",
        query_filter=tenant_filter(tenant_id),
        limit=k,
        with_payload=True,
    )
    return _to_hits(res.points)

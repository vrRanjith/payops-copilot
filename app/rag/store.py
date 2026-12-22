from dataclasses import asdict
from functools import cache

from qdrant_client import QdrantClient, models

from app.rag import settings
from app.rag.chunking import Chunk
from app.rag.embeddings import Embedder
from app.rag.sparse import sparse_documents


@cache
def get_client() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL)


@cache
def get_embedder() -> Embedder:
    return Embedder()


def create_collection(name: str, dimension: int, recreate: bool = False) -> None:
    client = get_client()
    if client.collection_exists(name):
        if not recreate:
            return
        client.delete_collection(name)
    client.create_collection(
        name,
        vectors_config={"dense": models.VectorParams(size=dimension, distance=models.Distance.COSINE)},
        sparse_vectors_config={"bm25": models.SparseVectorParams(modifier=models.Modifier.IDF)},
    )
    # Payload indexes make filters fast. is_tenant=True tells Qdrant to store each tenant's
    # points together, so a tenant-filtered search only touches that tenant's data.
    client.create_payload_index(name, "tenant_id", models.KeywordIndexParams(
        type=models.KeywordIndexType.KEYWORD, is_tenant=True))
    client.create_payload_index(name, "source", models.PayloadSchemaType.KEYWORD)


def upsert_chunks(chunks: list[Chunk], collection: str = settings.COLLECTION, batch_size: int = 64) -> None:
    """Embed each chunk twice (dense meaning + BM25 keywords) and store it with its metadata."""
    embedder = get_embedder()
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        dense = embedder.embed_documents(batch)
        sparse = sparse_documents([c.index_text() for c in batch])
        points = [
            models.PointStruct(id=c.id, vector={"dense": d, "bm25": s}, payload=asdict(c))
            for c, d, s in zip(batch, dense, sparse)
        ]
        get_client().upsert(collection, points)
        print(f"  upserted {i + len(batch)}/{len(chunks)}")

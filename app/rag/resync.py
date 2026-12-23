from dataclasses import dataclass

from qdrant_client import models

from app.rag import settings
from app.rag.chunking import load_corpus
from app.rag.store import create_collection, get_client, get_embedder, upsert_chunks


@dataclass
class SyncReport:
    unchanged: int
    added: int
    deleted: int


def existing_ids(collection: str) -> set[str]:
    """Page through every point id in the collection (ids only: no vectors, no payload)."""
    client = get_client()
    ids: set[str] = set()
    offset = None
    while True:
        points, offset = client.scroll(collection, limit=256, offset=offset, with_payload=False, with_vectors=False)
        ids.update(str(p.id) for p in points)
        if offset is None:
            return ids


def sync(collection: str = settings.COLLECTION, dry_run: bool = False) -> SyncReport:
    """Make the index match the docs folder, touching only what changed.
    Chunk id = hash(tenant, source, content), so:
      new or edited text    -> a new id    -> embed + upsert it
      unchanged text        -> same id     -> skip it (no embedding cost)
      edited or deleted text -> its old id is no longer wanted -> delete it"""
    create_collection(collection, get_embedder().dimension())  # no-op if it already exists
    wanted = {c.id: c for c in load_corpus(settings.DOCS_DIR)}
    have = existing_ids(collection)

    to_add = [wanted[i] for i in wanted.keys() - have]
    to_delete = sorted(have - wanted.keys())
    report = SyncReport(unchanged=len(wanted.keys() & have), added=len(to_add), deleted=len(to_delete))
    if dry_run:
        return report

    # Upsert BEFORE delete: if the job crashes halfway, you have extra stale chunks for a moment,
    # never missing ones. Stale chunks get cleaned up on the next run.
    if to_add:
        upsert_chunks(to_add, collection)
    if to_delete:
        get_client().delete(collection, points_selector=models.PointIdsList(points=to_delete))
    return report

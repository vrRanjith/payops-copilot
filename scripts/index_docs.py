import time

from app.rag import settings
from app.rag.chunking import load_corpus
from app.rag.store import create_collection, get_embedder, upsert_chunks

start = time.perf_counter()
chunks = load_corpus(settings.DOCS_DIR)
dimension = get_embedder().dimension()
print(f"{len(chunks)} chunks, embedding model {settings.EMBED_MODEL} -> {dimension} dimensions")

create_collection(settings.COLLECTION, dimension, recreate=True)  # full rebuild (Day 13 adds incremental sync)
upsert_chunks(chunks)
print(f"indexed into '{settings.COLLECTION}' in {time.perf_counter() - start:.1f}s")

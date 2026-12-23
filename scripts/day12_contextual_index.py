import time
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from app.gateway import default_router
from app.rag import settings
from app.rag.chunking import load_corpus
from app.rag.store import create_collection, get_embedder, upsert_chunks

CONTEXT_COLLECTION = "docs_ctx"
SYSTEM = (
    "You help a search engine understand document chunks. Given a whole document and one chunk from it, "
    "write 1-2 short sentences that situate the chunk within the document: what product, topic and situation "
    "it is about. Reply with only those sentences."
)

router = default_router()
chunks = load_corpus(settings.DOCS_DIR)
by_source = defaultdict(list)
for c in chunks:
    by_source[c.source].append(c)

contextual = []
start = time.perf_counter()
for source, doc_chunks in by_source.items():
    document = (Path(settings.DOCS_DIR) / source).read_text(encoding="utf-8")
    for c in doc_chunks:
        # Document FIRST, chunk LAST: the long shared prefix is identical for every chunk of this
        # document, which is exactly what prompt caching rewards (Day 5).
        user = f"<document>\n{document}\n</document>\n\n<chunk>\n{c.text}\n</chunk>"
        r = router.complete(SYSTEM, user, max_tokens=2000)
        context = r.text.strip()
        contextual.append(replace(c, text=f"{context}\n\n{c.text}"))
        print(f"[{r.provider}] {source} #{c.chunk_index}: {context[:90]}")
        time.sleep(1)  # be gentle with free-tier rate limits

create_collection(CONTEXT_COLLECTION, get_embedder().dimension(), recreate=True)
upsert_chunks(contextual, collection=CONTEXT_COLLECTION)
print(f"{len(contextual)} contextualized chunks -> '{CONTEXT_COLLECTION}' in {time.perf_counter() - start:.0f}s")

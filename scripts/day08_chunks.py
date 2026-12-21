import random
from collections import Counter
from pathlib import Path

from app.rag import settings
from app.rag.chunking import estimate_tokens, fixed_size_chunks, load_corpus

chunks = load_corpus(settings.DOCS_DIR)
sizes = sorted(estimate_tokens(c.text) for c in chunks)

print(f"{len(chunks)} chunks from {len({c.source for c in chunks})} documents")
print("chunks per tenant:", dict(Counter(c.tenant_id for c in chunks)))
print(f"chunk size (est. tokens): min={sizes[0]}  median={sizes[len(sizes) // 2]}  max={sizes[-1]}")
print("oversized (>500 est. tokens):", sum(s > 500 for s in sizes))
print("tiny (<30 est. tokens):", sum(s < 30 for s in sizes))

print("\n=== 3 random chunks: read them. Would each one make sense to you on its own? ===")
for c in random.sample(chunks, k=min(3, len(chunks))):
    print(f"\n--- {c.source} | {c.heading_path} | id={c.id[:8]} ---\n{c.text[:400]}")

print("\n=== Fixed-size vs markdown-aware, on one document ===")
doc = sorted(Path(settings.DOCS_DIR).rglob("*.md"))[0]
naive = fixed_size_chunks(doc.read_text(encoding="utf-8"), size_tokens=60, overlap_tokens=10)
print(f"{doc.name}: fixed-size (60 tokens) gives {len(naive)} chunks. The first two:")
for piece in naive[:2]:
    print("   >>>", piece.replace("\n", " ")[:240])

from openai import OpenAI

from app.rag import settings
from app.rag.chunking import Chunk


class Embedder:
    """Turns text into dense vectors via any OpenAI-compatible /embeddings endpoint."""

    def __init__(self, base_url: str = settings.EMBED_BASE_URL, api_key: str = settings.EMBED_API_KEY,
                 model: str = settings.EMBED_MODEL, batch_size: int = 32):
        self.client = OpenAI(base_url=base_url, api_key=api_key, timeout=120.0, max_retries=3)
        self.model = model
        self.batch_size = batch_size

    def embed_documents(self, chunks: list[Chunk]) -> list[list[float]]:
        texts = [settings.EMBED_DOC_TEMPLATE.format(title=c.heading_path or c.title, text=c.text) for c in chunks]
        return self._embed(texts)

    def embed_query(self, query: str) -> list[float]:
        return self._embed([settings.EMBED_QUERY_TEMPLATE.format(text=query)])[0]

    def dimension(self) -> int:
        return len(self.embed_query("dimension probe"))

    def _embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):  # batching: 1 request per 32 texts, not 32 requests
            r = self.client.embeddings.create(model=self.model, input=texts[i:i + self.batch_size])
            vectors.extend(d.embedding for d in sorted(r.data, key=lambda d: d.index))
        return vectors

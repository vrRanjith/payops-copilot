import os

from dotenv import load_dotenv

load_dotenv()

# Embeddings: any OpenAI-compatible /embeddings endpoint. Default: local Ollama (free, no rate limits).
EMBED_BASE_URL = os.getenv("EMBED_BASE_URL", "http://localhost:11434/v1")
EMBED_API_KEY = os.getenv("EMBED_API_KEY", "ollama")
EMBED_MODEL = os.getenv("EMBED_MODEL", "embeddinggemma")

# Many embedding models expect different text for queries vs documents (asymmetric retrieval).
# These two templates are the documented format for EmbeddingGemma and gemini-embedding-2.

EMBED_QUERY_TEMPLATE = os.getenv("EMBED_QUERY_TEMPLATE", "task: search result | query: {text}")
EMBED_DOC_TEMPLATE = os.getenv("EMBED_DOC_TEMPLATE", "title: {title} | text: {text}")

# vector database
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTIONS = os.getenv("RAG_COLLECTION", "docs")

# Corpus
DOCS_DIR = os.getenv("DOCS_DIR", "data/docs")

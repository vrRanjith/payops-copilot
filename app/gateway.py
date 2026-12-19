import os

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, PRICES
from app.providers.openai_compat import OpenAICompatProvider
from app.providers.router import FallbackRouter


def primary(base_url: str = LLM_BASE_URL, timeout: float = 30.0) -> OpenAICompatProvider:
    return OpenAICompatProvider("gemini", base_url, LLM_API_KEY, LLM_MODEL,
                                PRICES.get(LLM_MODEL, (0.0, 0.0)), timeout=timeout)


def local(temperature: float | None = None) -> OpenAICompatProvider:
    return OpenAICompatProvider("ollama", os.environ["FALLBACK_BASE_URL"], os.environ["FALLBACK_API_KEY"],
                                os.environ["FALLBACK_MODEL"], timeout=120.0, temperature=temperature)


def default_router() -> FallbackRouter:
    return FallbackRouter([primary(), local()])

from dataclasses import dataclass
from typing import Protocol


@dataclass
class Completion:
    text: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    list_cost_usd: float
    latency_s: float


class ProviderError(Exception):
    """Raised ONLY for failures where trying another provider makes sense."""


class LLMProvider(Protocol):
    name: str

    def complete(self, system: str, user: str, max_tokens: int = 4000) -> Completion: ...

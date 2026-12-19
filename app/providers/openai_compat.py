import time

import openai

from app.providers.base import Completion, ProviderError


class OpenAICompatProvider:
    def __init__(self, name: str, base_url: str, api_key: str, model: str,
                 price_per_1m: tuple[float, float] = (0.0, 0.0), timeout: float = 30.0,
                 temperature: float | None = None):
        self.name, self.model, self.price, self.temperature = name, model, price_per_1m, temperature
        self.client = openai.OpenAI(base_url=base_url, api_key=api_key, timeout=timeout, max_retries=2)

    def complete(self, system: str, user: str, max_tokens: int = 4000) -> Completion:
        optional = {"temperature": self.temperature} if self.temperature is not None else {}
        start = time.perf_counter()
        try:
            r = self.client.chat.completions.create(
                model=self.model, max_tokens=max_tokens,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                **optional,
            )
        except (openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError) as e:
            raise ProviderError(f"{self.name} unavailable: {type(e).__name__}") from e
        # BadRequestError / AuthenticationError are NOT caught: they are bugs or config, not outages.
        u = r.usage
        cost = (u.prompt_tokens * self.price[0] + u.completion_tokens * self.price[1]) / 1_000_000
        return Completion(r.choices[0].message.content or "", self.name, self.model,
                          u.prompt_tokens, u.completion_tokens, round(cost, 6),
                          round(time.perf_counter() - start, 2))

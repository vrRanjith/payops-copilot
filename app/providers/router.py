import time

from app.providers.base import Completion, LLMProvider, ProviderError


class FallbackRouter:
    def __init__(self, providers: list[LLMProvider], failure_threshold: int = 3, cooldown_s: float = 30.0):
        self.providers = providers
        self.failure_threshold, self.cooldown_s = failure_threshold, cooldown_s
        self.failures: dict[str, int] = {}
        self.opened_at: dict[str, float] = {}

    def _is_open(self, name: str) -> bool:
        opened = self.opened_at.get(name)
        if opened is None:
            return False
        if time.monotonic() - opened >= self.cooldown_s:
            del self.opened_at[name]  # half-open: allow one trial request
            return False
        return True

    def _record(self, name: str, ok: bool) -> None:
        if ok:
            self.failures[name] = 0
            return
        self.failures[name] = self.failures.get(name, 0) + 1
        if self.failures[name] >= self.failure_threshold:
            self.opened_at[name] = time.monotonic()
            print(f"   [circuit OPEN for {name}]")

    def complete(self, system: str, user: str, max_tokens: int = 4000) -> Completion:
        errors = []
        for p in self.providers:
            if self._is_open(p.name):
                errors.append(f"{p.name}: circuit open (skipped)")
                continue
            try:
                result = p.complete(system, user, max_tokens)
                self._record(p.name, ok=True)
                return result
            except ProviderError as e:
                self._record(p.name, ok=False)
                errors.append(f"{p.name}: {e}")
        raise ProviderError("all providers failed → " + " | ".join(errors))

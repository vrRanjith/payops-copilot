import json
import time

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from openai import OpenAI

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, REASONING_EFFORT, PRICES


client = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY, timeout=60.0, max_retries=2)
LOG_FILE = Path("logs/llm_calls.jsonl")


@dataclass
class LLMResult:
    text: str
    model: str
    input_tokens: str
    output_tokens: str
    list_cost_usd: float
    latency_s: float
    finish_reason: str


def list_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    in_price, out_price = PRICES.get(model, (0.0, 0.0))
    return round((input_tokens * in_price + output_tokens * out_price) / 1_000_000, 6)


def ask(prompt: str, system: str | None = None, reasoning_effort: str | None = REASONING_EFFORT,
        temperature: float | None = None, max_tokens: int = 8000, prompt_id: str | None = None) -> LLMResult:
    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    optional = {}
    if reasoning_effort:
        optional["reasoning_effort"] = reasoning_effort
    if temperature:
        optional["temperature"] = temperature

    start = time.perf_counter()
    r = client.chat.completions.create(model=LLM_MODEL, messages=messages, max_tokens=max_tokens, **optional)
    latency = round(time.perf_counter() - start, 2)


    choice = r.choices[0]
    result = LLMResult(
        text=choice.message.content or "",
        model=r.model,
        input_tokens=r.usage.prompt_tokens,
        output_tokens=r.usage.completion_tokens,
        list_cost_usd=list_cost_usd(LLM_MODEL, r.usage.prompt_tokens, r.usage.completion_tokens),
        latency_s=latency,
        finish_reason=choice.finish_reason
    )
    _log(result, prompt, prompt_id)
    return result


def _log(result:LLMResult, prompt: str, prompt_id: str | None = None) -> None:
    LOG_FILE.parent.mkdir(exist_ok=True)
    record = {"ts": datetime.now(timezone.utc).isoformat(), "prompt_preview": prompt[:80],**asdict(result)}
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
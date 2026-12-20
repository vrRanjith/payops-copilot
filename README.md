# PayOps Copilot

An AI assistant for payment-operations teams, built in public over 6 weeks.
Week 1: the **LLM gateway**, the production layer between the product and the models.

## Architecture
```mermaid
flowchart LR
    Client -->|REST / SSE| API[FastAPI]
    API --> IDEM[(Idempotency store)]
    API --> EXT[Extraction\nstructured outputs + business rules]
    API --> AGENT[Tool-calling loop\ntenant-scoped, read-only tools]
    EXT --> GW[Gateway / FallbackRouter\ncircuit breaker]
    AGENT --> GW
    GW --> CLOUD[Cloud LLM\nGemini via OpenAI-compatible API]
    GW --> OLLAMA[Local model via Ollama]
    GW --> LOG[(Call log: tokens, cost,\nlatency, prompt_id)]
```

## What's implemented
| Capability | Detail |
|---|---|
| Structured extraction | Typed schema + business-rule validation with one corrective retry |
| Tool calling | Loop written from scratch; tenant id injected server-side; no write tools |
| Streaming | SSE with TTFT / total latency in the final event |
| Idempotency | Stripe-style Idempotency-Key, body hashing, replay, conflict handling |
| Provider-agnostic | One adapter for any OpenAI-compatible provider; swap providers via config |
| Provider fallback | Cloud → local model on outages and rate limits, circuit breaker, only on availability errors |
| Prompt caching | Verified cache behavior on a <N>-token runbook; projected cost with vs without caching |
| Prompts as code | Versioned prompt files, hash-based ids logged per call |

## Measured results
| Experiment | Result |
|---|---|
| Prompt v1 → v2 (10 labeled tickets) | issue_type <a>/10 → <b>/10 ... |
| Prompt caching (projected at list price, 10K calls/day) | $<x> → $<y> per day |
| TTFT vs total latency | <t1>s vs <t2>s |
| Circuit breaker | outage latency <a>s → <b>s after the circuit opened |

## Run it
uv sync · copy .env.example to .env and set LLM_BASE_URL / LLM_API_KEY / LLM_MODEL (any OpenAI-compatible provider) · uv run uvicorn app.main:app --reload

## Roadmap
Week 2: RAG over gateway docs · Week 3: eval harness + CI gate · Week 4: agent + MCP · Week 5: observability + deploy · Week 6: fine-tuned router

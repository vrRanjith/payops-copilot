# PayOps Copilot

An AI assistant for payment-operations teams, built in public over 6 weeks.
Week 1: the **LLM gateway**, the production layer between the product and the models.

## Architecture
```mermaid
flowchart LR
    Client -->|REST / SSE| API[FastAPI]
    API --> IDEM[(Idempotency store)]
    API --> EXT["Extraction<br/>structured outputs + business rules"]
    API --> AGENT["Tool-calling loop<br/>tenant-scoped, read-only tools"]
    EXT --> GW["Gateway / FallbackRouter<br/>circuit breaker"]
    AGENT --> GW
    GW --> CLOUD["Cloud LLM<br/>Gemini via OpenAI-compatible API"]
    GW --> OLLAMA[Local model via Ollama]
    GW --> LOG[("Call log: tokens, cost,<br/>latency, prompt_id")]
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
| Prompt v1 → v2 (10 hand-labeled tickets) | urgency 4/10 → 8/10 · issue_type 3/10 → 10/10 (after fixing labels) |
| Eval hygiene | First run showed issue_type 3/10; 6 of 7 failures were invalid labels. Added a schema check for the golden set. |
| Circuit breaker (simulated outage) | ~12–15s per request → ~2.6s once the circuit opened |
| TTFT vs total latency (streaming) | 0.48s vs 1.2s (Day 4 measurements) |
| Prompt caching | Gemini's OpenAI-compatible layer doesn't report cached tokens (None), so caching couldn't be verified; it needs the native API. Projected input cost at list price, 10K calls/day × 3,110 input tokens: $7.78 → $1.03 per day (projection, not measured; output cost excluded). |

## Run it
uv sync · copy .env.example to .env and set LLM_BASE_URL / LLM_API_KEY / LLM_MODEL (any OpenAI-compatible provider) · uv run uvicorn app.main:app --reload

## Roadmap
Week 2: RAG over gateway docs · Week 3: eval harness + CI gate · Week 4: agent + MCP · Week 5: observability + deploy · Week 6: fine-tuned router



## Week 2: Docs Knowledge Service (RAG)

```mermaid
flowchart LR
    subgraph Ingestion
      D["docs/public + docs/tenants"] --> C["Markdown-aware chunker<br/>content-hash ids"]
      C --> E["Embeddings<br/>OpenAI-compatible API, local by default"]
      C --> B[BM25 sparse]
      E --> Q[("Qdrant<br/>dense + bm25<br/>tenant index")]
      B --> Q
      S["sync job<br/>add / delete by hash"] --> Q
    end
    U["Client<br/>X-Tenant-Id"] --> A["/ask"]
    A --> R["Hybrid search, tenant pre-filter<br/>RRF fusion"]
    R --> Q
    R --> RR[Cross-encoder rerank]
    RR --> G{Score gate}
    G -->|low| N["I don't know"]
    G -->|ok| L["LLM via gateway<br/>structured answer + citations"]
    L --> V["Citation validation<br/>+1 corrective retry"]
```

| Capability | Detail |
|---|---|
| Chunking | Heading-aware, whole paragraphs, heading path as context, deterministic content-hash IDs |
| Retrieval | Hybrid (dense + BM25) fused with RRF inside Qdrant; cross-encoder rerank of top 20 |
| Multi-tenancy | Tenant pre-filter in every sub-search, tenant-indexed payload, 20 attack tests across 5 search modes |
| Freshness | Incremental sync: only new/edited chunks re-embedded, deletes handled, idempotent |
| Grounding | Citations as a validated structured field; 3-gate "I don't know" (retrieval score, model, citations) |

| Retrieval eval (<N> labeled questions) | hit@1 | hit@3 | MRR | avg ms |
|---|---|---|---|---|
| dense | | | | |
| hybrid | | | | |
| hybrid + rerank | | | | |
| contextual / multi-query | | | | |



## Week 3: Evaluation (how I know it works)

```mermaid
flowchart LR
    A[Real questions] --> B[Traces]
    B --> C[Error analysis:<br/>labeled failure taxonomy]
    C --> D[Eval set<br/>47 items, 6 types]
    D --> E[Retrieval metrics<br/>recall / MRR / nDCG]
    D --> F[Generation metrics<br/>code checks + LLM judges]
    F --> G[Judge calibration<br/>TPR / TNR vs my labels]
    E --> H{CI gate}
    F --> H
    H -->|below threshold| I[PR blocked]
    J[/ask in production] --> K[Traces + feedback]
    K -->|failures become items| D
```

- **Eval set:** 47 human-curated items across lookup (17) / procedure (1) / vague (10) / multi-source (3) / unanswerable (8) / cross-tenant (8)
- **Retrieval:** `hybrid+rerank` (production default) recall@5 0.90, MRR 0.86; `mmr` recall@5 1.00, MRR 0.81 (table in `reports/retrieval.md`)
- **Generation (`rag_answer.v1`):** correctness 0.677 (21/31), faithfulness 1.000 (24/24), false refusals 0.226 (7/31), correct refusals 1.000 (16/16)
- **LLM judge calibrated against my own labels (`32` rows):** TPR 100%, TNR 100% (`0` verdicts flipped across back-to-back runs)
- **CI:** every PR runs the evals in GitHub Actions (Qdrant service + Ollama) and fails below thresholds (`evals/thresholds.json`)
- **Online:** `trace_id` on every answer, tenant-checked feedback (`POST /feedback`), card numbers redacted (Luhn) before LLM/logs (`8/8` red-team checks passed)
- Full report: [`reports/EVAL_REPORT.md`](reports/EVAL_REPORT.md)
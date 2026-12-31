import json
import time
from typing import Literal

import openai
from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from app import idempotency
from app.ab import variant_for
from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
from app.extract import ExtractionError, extract_issue
from app.llm import ask
from app.observability import add_feedback, save_trace
from app.rag.answer import RAGAnswer, answer_question
from app.safety import redact_pans
from app.schemas import PaymentIssue

app = FastAPI(title="PayOps Copilot")
async_client = openai.AsyncOpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY, timeout=60.0, max_retries=2)


class ExtractRequest(BaseModel):
    text: str


@app.post("/extract", response_model=PaymentIssue)
def extract(req: ExtractRequest, response: Response) -> PaymentIssue:
    try:
        issue, prompt_id = extract_issue(req.text)
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))
    response.headers["X-Prompt-Id"] = prompt_id
    return issue


class ChatRequest(BaseModel):
    message: str


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    async def events():
        start = time.perf_counter()
        first_token_at = None
        finish_reason, usage = None, None
        try:
            stream = await async_client.chat.completions.create(
                model=LLM_MODEL, max_tokens=8000, stream=True,
                stream_options={"include_usage": True},
                messages=[{"role": "user", "content": req.message}],
            )
            async for chunk in stream:
                if chunk.usage:
                    usage = chunk.usage
                if not chunk.choices:
                    continue
                choice = chunk.choices[0]
                if choice.delta.content:
                    if first_token_at is None:
                        first_token_at = time.perf_counter() - start
                    yield f"data: {json.dumps({'type': 'text', 'text': choice.delta.content})}\n\n"
                if choice.finish_reason:
                    finish_reason = choice.finish_reason
            yield "data: " + json.dumps({
                "type": "done",
                "finish_reason": finish_reason,
                "output_tokens": usage.completion_tokens if usage else None,
                "ttft_s": round(first_token_at or 0, 2),
                "total_s": round(time.perf_counter() - start, 2),
            }) + "\n\n"
        except openai.APIError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")


@app.post("/chat")
def chat(req: ChatRequest, idempotency_key: str = Header(...)):
    body = req.model_dump()
    try:
        stored = idempotency.begin(idempotency_key, idempotency.request_hash(body))
    except idempotency.IdempotencyConflict as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    if stored is not None:
        return JSONResponse(stored, headers={"Idempotent-Replayed": "true"})

    try:
        result = ask(req.message)
    except Exception:
        idempotency.abandon(idempotency_key)
        raise
    response = {"answer": result.text, "list_cost_usd": result.list_cost_usd, "model": result.model}
    idempotency.complete(idempotency_key, response)
    return response


# answers over the docs, with citations
class AskRequest(BaseModel):
    question: str


class AskResponse(RAGAnswer):
    trace_id: str   # the handle for feedback and for finding this exact request in the traces
    variant: str


# A/B test the answer prompt. Change the experiment name to reshuffle; set split to [100, 0] to stop.
EXPERIMENT, VARIANTS, SPLIT = "rag-answer-v1-vs-v2", ["v1", "v2"], [50, 50]


@app.post("/ask", response_model=AskResponse)
def ask_docs(req: AskRequest, x_tenant_id: str = Header(...)) -> AskResponse:
    # STAND-IN FOR REAL AUTH: here the client sends X-Tenant-Id, so a caller could claim any tenant.
    # In production the tenant comes from a verified token
    question = redact_pans(req.question)   # card numbers never reach the LLM, logs or traces
    variant = variant_for(x_tenant_id, EXPERIMENT, VARIANTS, SPLIT)
    trace: dict = {}
    result = answer_question(question, tenant_id=x_tenant_id, prompt_version=variant, trace=trace)
    trace_id = save_trace(x_tenant_id, question, result.answer, result.can_answer, variant, trace)
    return AskResponse(**result.model_dump(), trace_id=trace_id, variant=variant)


class FeedbackRequest(BaseModel):
    trace_id: str
    rating: Literal[-1, 1]      # thumbs down / thumbs up
    comment: str | None = None


@app.post("/feedback", status_code=204)
def feedback(req: FeedbackRequest, x_tenant_id: str = Header(...)) -> None:
    comment = redact_pans(req.comment) if req.comment else None
    if not add_feedback(req.trace_id, x_tenant_id, req.rating, comment):
        # 404 (not 403) for another tenant's trace: don't even confirm that it exists
        raise HTTPException(status_code=404, detail="trace not found")

import time
from html import escape

from pydantic import BaseModel, Field

from app.config import LLM_MODEL
from app.llm import client
from app.prompts import load_prompt
from app.rag.retrieve import Hit, search

_parse = getattr(client.chat.completions, "parse", None) or client.beta.chat.completions.parse

# Cross-encoder scores are logits: clearly relevant chunks score well above 0, unrelated ones far below.
MIN_RERANK_SCORE = -5.0
NO_ANSWER = "I couldn't find this in the documentation available to you."


class LLMAnswer(BaseModel):
    can_answer: bool = Field(description="false if the sources do not contain the answer")
    answer: str = Field(description="the answer with [n] citations, or a short explanation of what is missing")
    citations: list[int] = Field(description="the numbers of the sources the answer uses, e.g. [1, 3]")


class Citation(BaseModel):
    number: int
    source: str
    heading_path: str


class RAGAnswer(BaseModel):
    answer: str
    can_answer: bool
    citations: list[Citation]
    prompt_id: str | None = None


def format_sources(hits: list[Hit]) -> str:
    blocks = [
        f'<source number="{n}" file="{escape(h.source)}" section="{escape(h.heading_path)}">\n{h.text}\n</source>'
        for n, h in enumerate(hits, 1)
    ]
    return "<sources>\n" + "\n\n".join(blocks) + "\n</sources>"


def citation_errors(llm: LLMAnswer, n_sources: int) -> list[str]:
    """Business rules for a grounded answer, checked in code (the Day 2 pattern)."""
    if not llm.can_answer:
        return []
    if not llm.answer.strip():  # found in Day 15 error analysis: an empty answer passed every gate
        return ["can_answer is true but the answer is empty: write the answer"]
    if not llm.citations:
        return ["can_answer is true but citations is empty: list the source numbers you used"]
    bad = [n for n in llm.citations if n < 1 or n > n_sources]
    return [f"citations {bad} don't exist: only sources 1-{n_sources} were provided"] if bad else []


def answer_question(question: str, tenant_id: str, k: int = 5, max_attempts: int = 2,
                    prompt_version: str = "v1", trace: dict | None = None) -> RAGAnswer:
    """trace (Day 15): pass an empty dict and it gets filled with what happened inside:
    which chunks were retrieved, which gate decided the outcome, how many LLM attempts, timings.
    The answer alone can't tell you WHY it's wrong; the trace can."""
    t = trace if trace is not None else {}
    start = time.perf_counter()

    hits = search(question, tenant_id, mode="hybrid", k=k, rerank=True)
    t["retrieval_ms"] = round((time.perf_counter() - start) * 1000)
    t["hits"] = [{"id": h.id, "source": h.source, "heading_path": h.heading_path,
                  "score": round(h.score, 3), "text": h.text} for h in hits]
    t["attempts"] = 0

    def done(result: RAGAnswer, gate: str) -> RAGAnswer:
        t["gate"] = gate  # which rule decided the outcome
        t["total_ms"] = round((time.perf_counter() - start) * 1000)
        return result

    # Gate 1 (retrieval): nothing relevant retrieved -> don't call the LLM at all. Cheaper, and it can't hallucinate.
    if not hits or hits[0].score < MIN_RERANK_SCORE:
        return done(RAGAnswer(answer=NO_ANSWER, can_answer=False, citations=[]), "retrieval_threshold")

    system, prompt_id = load_prompt("rag_answer", prompt_version)
    t["prompt_id"] = prompt_id
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"{format_sources(hits)}\n\n<question>\n{question}\n</question>"},
    ]
    for _ in range(max_attempts):
        t["attempts"] += 1
        r = _parse(model=LLM_MODEL, messages=messages, response_format=LLMAnswer, max_tokens=8000)
        choice = r.choices[0]
        if choice.finish_reason != "stop" or choice.message.parsed is None:
            t["finish_reason"] = choice.finish_reason
            return done(RAGAnswer(answer=NO_ANSWER, can_answer=False, citations=[], prompt_id=prompt_id),
                        "bad_finish")
        llm = choice.message.parsed

        # Gate 2 (generation): the model says the sources don't contain the answer.
        if not llm.can_answer:
            return done(RAGAnswer(answer=llm.answer, can_answer=False, citations=[], prompt_id=prompt_id),
                        "model_refused")

        # Gate 3 (citations): every cited number must point at a source we actually sent.
        errors = citation_errors(llm, len(hits))
        if not errors:
            citations = [Citation(number=n, source=hits[n - 1].source, heading_path=hits[n - 1].heading_path)
                         for n in sorted(set(llm.citations))]
            return done(RAGAnswer(answer=llm.answer, can_answer=True, citations=citations, prompt_id=prompt_id),
                        "answered")

        t.setdefault("citation_errors", []).extend(errors)
        messages.append({"role": "assistant", "content": llm.model_dump_json()})
        messages.append({"role": "user", "content": "Fix these problems and answer again: " + "; ".join(errors)})

    return done(RAGAnswer(answer=NO_ANSWER, can_answer=False, citations=[], prompt_id=prompt_id),
                "citations_invalid")

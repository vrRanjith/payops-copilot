import os
from functools import cache

from openai import OpenAI
from pydantic import BaseModel, Field

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
from app.evals.dataset import EvalItem
from app.prompts import load_prompt
from app.rag.answer import RAGAnswer


class Verdict(BaseModel):
    # reasoning comes FIRST: the model writes it's analysis before it commits to pass/fail.
    reasoning: str = Field(description="the step-by-step check described in the instructions")
    passed: bool


@cache
def _judge():
    client = OpenAI(base_url=os.getenv("JUDGE_BASE_URL", LLM_BASE_URL),
                    api_key=os.getenv("JUDGE_API_KEY", LLM_API_KEY), timeout=120.0, max_retries=2)
    parse = getattr(client.chat.completions, "parse", None) or client.beta.chat.completions.parse
    return parse, os.getenv("JUDGE_MODEL", LLM_MODEL)


def _ask_judge(prompt_name: str, version: str, user: str) -> tuple[Verdict, str]:
    system, prompt_id = load_prompt(prompt_name, version)
    parse, model = _judge()
    r = parse(model=model, response_format=Verdict, max_tokens=8000,
              messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    verdict = r.choices[0].message.parsed
    if r.choices[0].finish_reason != "stop" or verdict is None:
        raise RuntimeError(f"judge returned no verdict (finish_reason={r.choices[0].finish_reason})")
    return verdict, prompt_id

def judge_faithfulness(answer: str, sources_text: str, version: str = "v1") -> tuple[Verdict, str]:
    """Is every claim in the answer supported by the sources the model was given? (reference-free)"""
    user = f"<sources>\n{sources_text}\n</sources>\n\n<answer>\n{answer}\n</answer>"
    return _ask_judge("judge_faithfulness", version, user)


def judge_correctness(question: str, answer: str, reference: str, version: str = "v1") -> tuple[Verdict, str]:
    """Does the answer contain the key facts of the human-written reference answer?"""
    user = (f"<question>\n{question}\n</question>\n\n<reference>\n{reference}\n</reference>\n\n"
            f"<answer>\n{answer}\n</answer>")
    return _ask_judge("judge_correctness", version, user)


# ---- Deterministic checks: free, instant, never wrong. Use code whenever code can decide. ----
def refusal_correct(item: EvalItem, ans: RAGAnswer) -> bool:
    """Refuse types must be refused; answerable items must be answered."""
    return ans.can_answer != item.should_refuse

def cites_expected_source(item: EvalItem, ans: RAGAnswer) -> bool:
    """For an answered item: did at least one citation point at a file that really contains the answer?"""
    return any(c.source in item.expected_sources for c in ans.citations)


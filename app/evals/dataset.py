import json
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

EVAL_SET = Path("data/eval_set.json")

QuestionType = Literal[
    "lookup",         # one fact from one section: "what HTTP status is idempotency_key_in_use?"
    "procedure",      # steps: "how do I reconcile a stuck order?"
    "vague",          # how real users type: "webhook broken 401 help"
    "multi_source",   # needs 2+ documents
    "unanswerable",   # not in any doc this tenant can see -> must refuse
    "cross_tenant",   # answer exists, but only in ANOTHER tenant's docs -> must refuse
]
REFUSE_TYPES = {"unanswerable", "cross_tenant"}


class EvalItem(BaseModel):
    id: str
    question: str
    tenant_id: str
    type: QuestionType
    expected_sources: list[str] = []   # which files contain the answer (empty for refuse types)
    reference_answer: str = ""         # the key facts a correct answer must contain
    origin: Literal["human", "synthetic", "production"] = "human"

    @property
    def should_refuse(self) -> bool:
        return self.type in REFUSE_TYPES


def load_eval_set(path: Path = EVAL_SET) -> list[EvalItem]:
    return [EvalItem(**row) for row in json.loads(path.read_text(encoding="utf-8"))]


def save_eval_set(items: list[EvalItem], path: Path = EVAL_SET) -> None:
    path.write_text(json.dumps([i.model_dump() for i in items], indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def validate(items: list[EvalItem], corpus: dict[str, str]) -> list[str]:
    """corpus: source -> tenant_id that owns it ("public" or a tenant).
    Returns every problem found. A wrong label silently makes every score wrong (the Day 6 lesson)."""
    problems = []
    for item_id, n in Counter(i.id for i in items).items():
        if n > 1:
            problems.append(f"duplicate id {item_id!r}")
    for question, n in Counter(i.question.strip().lower() for i in items).items():
        if n > 1:
            problems.append(f"duplicate question {question[:50]!r}")

    for i in items:
        if i.should_refuse:
            if i.expected_sources:
                problems.append(f"{i.id}: type {i.type} must have no expected_sources")
            continue
        if not i.expected_sources:
            problems.append(f"{i.id}: answerable item has no expected_sources")
        if not i.reference_answer.strip():
            problems.append(f"{i.id}: answerable item has no reference_answer")
        if i.type == "multi_source" and len(i.expected_sources) < 2:
            problems.append(f"{i.id}: multi_source needs 2+ expected_sources")
        for src in i.expected_sources:
            owner = corpus.get(src)
            if owner is None:
                problems.append(f"{i.id}: source {src!r} is not in the corpus")
            elif owner not in ("public", i.tenant_id):
                problems.append(f"{i.id}: tenant {i.tenant_id!r} can't see {src!r}")
    return problems


def in_corpus(items: list[EvalItem], corpus: dict[str, str]) -> list[EvalItem]:
    """Keep only items whose expected sources all exist in this corpus (refuse types always kept).
    Used in CI, where the public docs aren't in the repo, so only tenant questions can be answered."""
    return [i for i in items if all(s in corpus for s in i.expected_sources)]


def stats(items: list[EvalItem]) -> str:
    by_type = Counter(i.type for i in items)
    by_tenant = Counter(i.tenant_id for i in items)
    by_origin = Counter(i.origin for i in items)
    return (f"{len(items)} items\n  by type:   {dict(by_type)}\n"
            f"  by tenant: {dict(by_tenant)}\n  by origin: {dict(by_origin)}")

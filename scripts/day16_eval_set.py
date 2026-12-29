import argparse
import json
import random
from pathlib import Path

from pydantic import BaseModel, Field

from app.evals.dataset import EVAL_SET, EvalItem, load_eval_set, save_eval_set, stats, validate
from app.rag import settings
from app.rag.chunking import load_corpus

CANDIDATES = Path("evals/candidates.json")
TENANTS = ["acme", "globex"]
# (who is asking, the question type that style produces)
STYLES = [
    ("a precise payments engineer who uses exact technical terms", "lookup"),
    ("a busy support agent who types short, vague, lowercase messages", "vague"),
    ("an Indian support agent who mixes Hindi and English (Hinglish)", "vague"),
]


def corpus_owners() -> dict[str, str]:
    return {c.source: c.tenant_id for c in load_corpus(settings.DOCS_DIR)}


def bootstrap(_args) -> None:
    if EVAL_SET.exists():
        raise SystemExit(f"{EVAL_SET} already exists; not overwriting it.")
    old = json.load(open("data/retrieval_eval.json", encoding="utf-8"))
    items = [EvalItem(id=f"q{n:03d}", question=q["question"], tenant_id=q["tenant_id"],
                      type="multi_source" if len(q["expected_sources"]) > 1 else "lookup",
                      expected_sources=q["expected_sources"])
             for n, q in enumerate(old, 1)]
    save_eval_set(items)
    print(f"wrote {len(items)} items to {EVAL_SET}. Now: fix each 'type' and write each 'reference_answer'.")


class Draft(BaseModel):
    question: str = Field(description="the question, written in the requested style")
    reference_answer: str = Field(description="the key facts from the text that answer it, in one or two sentences")


SYNTH_SYSTEM = """You write test questions for a payments documentation assistant.
Given one section of documentation, write ONE question that this section answers, as {style} would ask it.
Rules:
- The answer must be in the section. Don't ask about anything the section doesn't say.
- Paraphrase: don't copy distinctive phrases from the section into the question. Real users don't know the
  document's wording, and copied words make keyword search look better than it is.
- reference_answer: the key facts from the section that answer the question."""


def synthesize(args) -> None:
    from app.config import LLM_MODEL  # imported here so 'check' works without LLM settings
    from app.llm import client
    parse = getattr(client.chat.completions, "parse", None) or client.beta.chat.completions.parse

    rng = random.Random(args.seed)   # seeded: the same --seed picks the same chunks
    chunks = [c for c in load_corpus(settings.DOCS_DIR) if len(c.text) > 200]
    picked = rng.sample(chunks, min(args.n, len(chunks)))
    out = []
    for n, chunk in enumerate(picked):
        style, qtype = STYLES[n % len(STYLES)]
        tenant = chunk.tenant_id if chunk.tenant_id != "public" else rng.choice(TENANTS)
        r = parse(model=LLM_MODEL, response_format=Draft, max_tokens=4000, messages=[
            {"role": "system", "content": SYNTH_SYSTEM.format(style=style)},
            {"role": "user", "content": f"<section title=\"{chunk.heading_path}\">\n{chunk.text}\n</section>"},
        ])
        draft = r.choices[0].message.parsed
        if draft is None:
            continue
        out.append({"keep": False, "question": draft.question, "tenant_id": tenant, "type": qtype,
                    "expected_sources": [chunk.source], "reference_answer": draft.reference_answer,
                    "origin": "synthetic", "_chunk": f"{chunk.source} > {chunk.heading_path}"})
        print(f"[{n + 1}/{len(picked)}] {draft.question[:80]}")
    CANDIDATES.parent.mkdir(parents=True, exist_ok=True)
    CANDIDATES.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n{len(out)} candidates -> {CANDIDATES}. Review each: fix it, set \"keep\": true, set the right type.")


def merge(_args) -> None:
    items = load_eval_set()
    kept = [c for c in json.loads(CANDIDATES.read_text(encoding="utf-8")) if c.get("keep")]
    next_n = sum(1 for i in items if i.origin == "synthetic") + 1
    for n, c in enumerate(kept, next_n):
        fields = {k: v for k, v in c.items() if k not in ("keep", "_chunk")}
        items.append(EvalItem(id=f"s{n:03d}", **fields))
    save_eval_set(items)
    print(f"merged {len(kept)} candidates. Run 'check' next.")


def check(_args) -> None:
    items = load_eval_set()
    print(stats(items))
    problems = validate(items, corpus_owners())
    if problems:
        raise SystemExit("\nFix these first:\n  " + "\n  ".join(problems))
    print("\nOK: every label is consistent with the corpus.")


parser = argparse.ArgumentParser()
sub = parser.add_subparsers(dest="command", required=True)
sub.add_parser("bootstrap").set_defaults(run=bootstrap)
p = sub.add_parser("synthesize")
p.add_argument("--n", type=int, default=20)
p.add_argument("--seed", type=int, default=7)
p.set_defaults(run=synthesize)
sub.add_parser("merge").set_defaults(run=merge)
sub.add_parser("check").set_defaults(run=check)

args = parser.parse_args()
args.run(args)

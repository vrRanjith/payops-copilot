import argparse
import json
import time

from app.rag import settings
from app.rag.chunking import load_corpus
from app.rag.query_transform import multi_query_search
from app.rag.retrieve import search

# Each config is one way of retrieving: a function (question, tenant_id, k) -> hits.
CONFIGS = {
    "dense": lambda q, t, k: search(q, t, mode="dense", k=k),
    "sparse": lambda q, t, k: search(q, t, mode="sparse", k=k),
    "hybrid": lambda q, t, k: search(q, t, mode="hybrid", k=k),
    "hybrid+rerank": lambda q, t, k: search(q, t, mode="hybrid", k=k, rerank=True),
    "mmr": lambda q, t, k: search(q, t, k=k, mmr=True),
    "multi-query": lambda q, t, k: multi_query_search(q, t, k=k),
    "contextual": lambda q, t, k: search(q, t, mode="hybrid", k=k, collection="docs_ctx"),
}

parser = argparse.ArgumentParser()
parser.add_argument("--configs", nargs="+", default=["dense", "sparse", "hybrid"])
parser.add_argument("--k", type=int, default=5)
parser.add_argument("--verbose", action="store_true")
args = parser.parse_args()

dataset = json.load(open("data/retrieval_eval.json", encoding="utf-8"))

# 1) Validate the labels first (the Day 6 lesson): a label that can't be right makes every score wrong.
sources = {c.source: c.tenant_id for c in load_corpus(settings.DOCS_DIR)}
problems = []
for i, item in enumerate(dataset):
    for src in item["expected_sources"]:
        if src not in sources:
            problems.append(f"q{i}: expected source {src!r} is not in the corpus")
        elif sources[src] not in ("public", item["tenant_id"]):
            problems.append(f"q{i}: tenant {item['tenant_id']!r} is not allowed to see {src!r}")
if problems:
    raise SystemExit("Fix your labels first:\n  " + "\n  ".join(problems))

# 2) Score each config. hit@k: was a correct source in the top k?  MRR: average of 1/rank of the first correct one.
print(f"{len(dataset)} questions, k={args.k}\n")
print(f"{'config':16} {'hit@1':>6} {'hit@' + str(args.k):>6} {'MRR':>6} {'avg ms':>7}")
for name in args.configs:
    hit1 = hitk = rr = elapsed = 0.0
    misses = []
    for item in dataset:
        t = time.perf_counter()
        hits = CONFIGS[name](item["question"], item["tenant_id"], args.k)
        elapsed += time.perf_counter() - t
        ranks = [r for r, h in enumerate(hits, 1) if h.source in item["expected_sources"]]
        if ranks:
            hitk += 1
            hit1 += ranks[0] == 1
            rr += 1 / ranks[0]
        else:
            misses.append(item["question"])
    n = len(dataset)
    print(f"{name:16} {hit1 / n:6.2f} {hitk / n:6.2f} {rr / n:6.2f} {elapsed / n * 1000:7.0f}")
    if args.verbose:
        for q in misses:
            print(f"   MISS: {q}")

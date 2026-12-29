import argparse
import json
import time
from pathlib import Path
from statistics import mean


from app.evals.dataset import in_corpus, load_eval_set, validate
from app.evals.retrieval_metrics import dedupe, ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from app.rag import settings
from app.rag.chunking import load_corpus
from app.rag.retrieve import search


def multi_query(q, t, k):
    from app.rag.query_transform import multi_query_search
    return multi_query_search(q, t, k=k)


CONFIGS = {
    "dense": lambda q, t, k: search(q, t, mode="dense", k=k),
    "sparse": lambda q, t, k: search(q, t, mode="sparse", k=k),
    "hybrid": lambda q, t, k: search(q, t, mode="hybrid", k=k),
    "hybrid+rerank": lambda q, t, k: search(q, t, mode="hybrid", k=k, rerank=True),
    "mmr": lambda q, t, k: search(q, t, k=k, mmr=True),
    "multi-query": multi_query,
    "contextual": lambda q, t, k: search(q, t, mode="hybrid", k=k, collection="docs_ctx"),
}



parser = argparse.ArgumentParser()
parser.add_argument("--configs", nargs="+", default=["dense", "sparse", "hybrid", "hybrid+rerank", "mmr"])
parser.add_argument("--k", type=int, default=5)
parser.add_argument("--by-type", action="store_true", help="also break the best config down by question type")
parser.add_argument("--ci", action="store_true")
args = parser.parse_args()
k = args.k


corpus = {c.source: c.tenant_id for c in load_corpus(settings.DOCS_DIR)}
items = load_eval_set()
if args.ci:
    items = in_corpus(items, corpus)
problems = validate(items, corpus)
if problems:
    raise SystemExit("Fix your eval set first:\n  " + "\n  ".join(problems))


# Retrieval metrics only make sense when there IS a right document. 
items = [i for i in items if not i.should_refuse]
print(f"{len(items)} answerable items, k={k}\n")

results: dict[str, dict] = {}
per_item: dict[str, list[dict]] = {}
for name in args.configs:
    rows = []
    for item in items:
        start = time.perf_counter()
        hits = CONFIGS[name](item.question, item.tenant_id, k)
        ms = (time.perf_counter() - start) * 1000
        retrieved = dedupe([h.source for h in hits])
        relevant = set(item.expected_sources)
        rows.append({"id": item.id, "type": item.type, "ms": ms,
                     f"recall@{k}": recall_at_k(retrieved, relevant, k),
                     f"precision@{k}": precision_at_k(retrieved, relevant, k),
                     "mrr": reciprocal_rank(retrieved, relevant),
                     f"ndcg@{k}": ndcg_at_k(retrieved, relevant, k)})

    per_item[name] = rows
    metrics = [f"recall@{k}", f"precision@{k}", "mrr", f"ndcg@{k}"]
    results[name] = {m: round(mean(r[m] for r in rows), 3) for m in metrics}
    results[name]["avg_ms"] = round(mean(r["ms"] for r in rows))


# Markdown table
header = f"| config | recall@{k} | precision@{k} | MRR | nDCG@{k} | avg ms |"
lines = [header, "|---|---|---|---|---|---|"]
for name, r in results.items():
    lines.append(f"| {name} | {r[f'recall@{k}']:.2f} | {r[f'precision@{k}']:.2f} | {r['mrr']:.2f} "
                 f"| {r[f'ndcg@{k}']:.2f} | {r['avg_ms']} |")
table = "\n".join(lines)
print(table)



if args.by_type:
    best = max(results, key=lambda n: results[n][f"ndcg@{k}"])
    print(f"\nby question type ({best}, the best nDCG@{k}):")
    for qtype in sorted({r["type"] for r in per_item[best]}):
        rows = [r for r in per_item[best] if r["type"] == qtype]
        print(f"  {qtype:14} n={len(rows):3}  recall@{k} {mean(r[f'recall@{k}'] for r in rows):.2f}"
              f"  MRR {mean(r['mrr'] for r in rows):.2f}")
    misses = [r["id"] for r in per_item[best] if r[f"recall@{k}"] == 0]
    print(f"  complete misses: {misses or 'none'}")


out = Path("reports")
out.mkdir(exist_ok=True)
(out / "retrieval.json").write_text(json.dumps({"k": k, "n_items": len(items), "ci": args.ci, "configs": results},
                                               indent=2) + "\n", encoding="utf-8")
(out / "retrieval.md").write_text(f"{len(items)} answerable items, k={k}\n\n{table}\n", encoding="utf-8")
print("\n-> reports/retrieval.md, reports/retrieval.json")
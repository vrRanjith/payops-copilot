import argparse

from app.rag.retrieve import search

parser = argparse.ArgumentParser()
parser.add_argument("query")
parser.add_argument("--tenant", default="acme")
parser.add_argument("--mode", default="hybrid", choices=["dense", "sparse", "hybrid"])
parser.add_argument("--k", type=int, default=5)
parser.add_argument("--rerank", action="store_true")
parser.add_argument("--mmr", action="store_true")
args = parser.parse_args()

hits = search(args.query, args.tenant, mode=args.mode, k=args.k, rerank=args.rerank, mmr=args.mmr)
for rank, h in enumerate(hits, 1):
    preview = h.text[:150].replace("\n", " ")
    print(f"{rank}. [{h.score:.3f}] {h.source} | {h.heading_path}")
    print(f"   {preview}")

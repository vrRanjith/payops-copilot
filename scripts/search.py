import argparse

from app.rag.retrieve import search

parser = argparse.ArgumentParser()
parser.add_argument("query")
parser.add_argument("--tenant", default="acme")
parser.add_argument("--k", type=int, default=5)
args = parser.parse_args()

for rank, h in enumerate(search(args.query, args.tenant, k=args.k), 1):
    preview = h.text[:150].replace("\n", " ")
    print(f"{rank}. [{h.score:.3f}] {h.source} | {h.heading_path}")
    print(f"   {preview}")

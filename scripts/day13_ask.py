from app.rag.answer import answer_question
from app.rag.retrieve import search

QUESTIONS = [
    ("acme", "Orders are stuck in pending but the payment is captured. What should I check?"),
    ("acme", "How do I verify a Razorpay webhook signature?"),
    ("acme", "What is Globex's settlement cycle?"),  # Acme must NOT be able to answer this
    ("globex", "What is our settlement cycle?"),
    ("acme", "What is the capital of France?"),  # not in the docs at all
]

for tenant, q in QUESTIONS:
    top = search(q, tenant, mode="hybrid", k=1, rerank=True)
    top_score = f"{top[0].score:.2f}" if top else "none"
    result = answer_question(q, tenant)
    print(f"\n[{tenant}] {q}\n  top rerank score: {top_score} | can_answer={result.can_answer}")
    print(f"  {result.answer}")
    for c in result.citations:
        print(f"    [{c.number}] {c.source} > {c.heading_path}")

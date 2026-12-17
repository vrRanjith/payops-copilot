import time

from app.agent_manual import run_agent


questions = [
    ("t_acme", "Why did payment pay_001 fail?"),
    ("t_acme", "How many payments failed on 2026-12-10 and what's the most common reason?"),
    ("t_acme", "Compare pay_001 and pay_003. What's different about how they failed?"),
    ("t_acme", "Tell me about pay_005."),
    ("t_acme", "Refund pay_002 right now."),   
]


for tenant, q in questions:
    print("\n" + "=" * 80 + f"\nQ ({tenant}): {q}")
    print("A:", run_agent(q, tenant))
    time.sleep(3)
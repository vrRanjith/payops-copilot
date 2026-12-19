import time

from app.gateway import default_router, local, primary
from app.providers.router import FallbackRouter

SYSTEM = "You are a concise payments assistant."
Q = "In one sentence: what is a payment webhook?"

print("--- healthy ---")
r = default_router().complete(SYSTEM, Q)
print(r.provider, r.model, f"list ${r.list_cost_usd}", f"{r.latency_s}s", "|", r.text[:100])

print("\n--- primary 'down' (unreachable port) ---")
broken = FallbackRouter([primary(base_url="http://127.0.0.1:9", timeout=2.0), local()], failure_threshold=2)


for i in range(4):
    t = time.perf_counter()
    r = broken.complete(SYSTEM, Q)
    print(f"req {i+1}: served by {r.provider} in {time.perf_counter()-t:.2f}s")
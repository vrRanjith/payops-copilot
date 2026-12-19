import json
import time

import httpx

prompts = ["Say hello in one word.", "Explain card payment authorization vs capture in detail."]
for p in prompts:
    start = time.perf_counter()
    with httpx.stream("POST", "http://127.0.0.1:8000/chat/stream", json={"message": p}, timeout=120) as r:
        for line in r.iter_lines():
            if line.startswith("data: "):
                event = json.loads(line[6:])
                if event["type"] == "done":
                    print(f"{p[:40]:40} server_ttft={event['ttft_s']}s total={event['total_s']}s "
                          f"out_tokens={event['output_tokens']} client_total={time.perf_counter()-start:.2f}s")
                elif event["type"] == "error":
                    print("ERROR:", event["message"])
    time.sleep(3)

from app.gateway import local

SYSTEM = "Reply with a name only."
PROMPT = "Invent a name for a payments startup."

for t in [0.0, 1.2]:
    provider = local(temperature=t)
    names = [provider.complete(SYSTEM, PROMPT, max_tokens=50).text.strip() for _ in range(3)]
    print(f"temperature={t}: {names}")

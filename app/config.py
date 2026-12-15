import os

from dotenv import load_dotenv

load_dotenv()

LLM_BASE_URL = os.environ["LLM_BASE_URL"]
LLM_API_KEY = os.environ["LLM_API_KEY"]
LLM_MODEL = os.environ["LLM_MODEL"]
REASONING_EFFORT = os.environ["REASONING_EFFORT"]

PRICES: dict[str, tuple[float, float]] = {
    # Prices per 1 million tokens (USD)
    "gemini-3.8-flash": (0.75, 3.75),
}



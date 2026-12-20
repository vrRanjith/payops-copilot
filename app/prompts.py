import hashlib
from pathlib import Path

PROMPT_DIR = Path("prompts")


def load_prompt(name: str, version: str) -> tuple[str, str]:
    """Returns (prompt_text, prompt_id), e.g. ('...', 'ticket_extract.v2@3fa91c0e')."""
    text = (PROMPT_DIR / f"{name}.{version}.md").read_text(encoding="utf-8").strip()
    digest = hashlib.sha256(text.encode()).hexdigest()[:8]
    return text, f"{name}.{version}@{digest}"
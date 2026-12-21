import hashlib
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

# Any filed UUID works. it must never change, or every chunk id changes and the whole index is rebuilt.
ID_NAMESPACE = uuid.UUID("8a3c1f2e-5b7d-4e9a-9c1b-2d4f6a8e0b13")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")

@dataclass
class Chunk:
    id: str     # uuid5(tenant | source | content_hash): same content -> same id
    tenant_id: str
    source: str
    title: str
    heading_path: str
    text: str
    chunk_index: str
    content_hash: str

    def index_text(self) -> str:
        """What gets embedded and keyword-indexed: headings give the chunk its context."""
        return f"{self.heading_path}\n\n{self.text}" if self.heading_path else self.text


def estimate_tokens(text: str) -> int:
    """~4 characters per token for English. Good enough for sizing chunks; not for billing."""
    return max(1, len(text) // 4)

def split_sections(markdown: str) -> list[tuple[list[str], str]]:
    """Split a markdown document at headings. Returns (heading_stack, body) per section.
    Lines inside ``` code fences are never treated as headings."""
    sections: list[tuple[list[str], str]] = []
    stack: list[str] = []
    buf: list[str] = []
    in_code = False
    for line in markdown.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        match = None if in_code else HEADING.match(line)
        if match:
            if "\n".join(buf).strip():
                sections.append((stack.copy(), "\n".join(buf).strip()))
            buf = []
            level = len(match.group(1))
            stack = stack[: level - 1] + [match.group(2)]
        else:
            buf.append(line)
    if "\n".join(buf).strip():
        sections.append((stack.copy(), "\n".join(buf).strip()))
    return sections


def pack_paragraphs(body: str, max_tokens: int, overlap: int = 1) -> list[str]:
    """Greedily pack whole paragraphs into chunks of <= max_tokens, repeating the last
    `overlap` paragraph(s) at the start of the next chunk. A single paragraph bigger than
    max_tokens becomes its own (oversized) chunk; it is never cut mid-sentence."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    chunks: list[str] = []
    current: list[str] = []
    for p in paragraphs:
        if current and estimate_tokens("\n\n".join(current + [p])) > max_tokens:
            chunks.append("\n\n".join(current))
            current = current[-overlap:] if overlap else []
            if current and estimate_tokens("\n\n".join(current + [p])) > max_tokens:
                current = []  # the overlap alone would overflow: start clean
        current.append(p)
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def document_title(markdown: str, source: str) -> str:
    for line in markdown.splitlines():
        match = HEADING.match(line)
        if match and match.group(1) == "#":
            return match.group(2)
    return Path(source).stem


def chunk_markdown(markdown: str, source: str, tenant_id: str, max_tokens: int = 350) -> list[Chunk]:
    title = document_title(markdown, source)
    chunks: dict[str, Chunk] = {}
    index = 0
    for stack, body in split_sections(markdown):
        heading_path = " > ".join(stack)
        for text in pack_paragraphs(body, max_tokens):
            content_hash = hashlib.sha256(f"{heading_path}\n{text}".encode()).hexdigest()[:16]
            chunk_id = str(uuid.uuid5(ID_NAMESPACE, f"{tenant_id}|{source}|{content_hash}"))
            if chunk_id not in chunks: # identical text twice in one doc -> keep one
                chunks[chunk_id] = Chunk(chunk_id, tenant_id, source, title, heading_path, text,
                index, content_hash)
                index += 1
    return list(chunks.values())


def tenant_for(path: Path, root: Path) -> str:
    """data/docs/public/x.md -> "public";  data/docs/tenants/acme/x.md -> "acme"."""
    parts = path.relative_to(root).parts
    if parts[0] == "public":
        return "public"
    if parts[0] == "tenants" and len(parts) >= 3:
        return parts[1]
    raise ValueError(f"{path}: put docs under public/ or tenants/<tenant>/")


def load_corpus(root: str | Path, max_tokens: int = 350) -> list[Chunk]:
    root = Path(root)
    chunks: list[Chunk] = []
    for path in sorted(root.rglob("*.md")):
        source = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        chunks.extend(chunk_markdown(text, source, tenant_for(path, root), max_tokens))
    return chunks


def fixed_size_chunks(text: str, size_tokens: int = 350, overlap_tokens: int = 50) -> list[str]:
    """The naive baseline: cut every N characters, ignoring structure. Used only for comparison."""
    size, step = size_tokens * 4, (size_tokens - overlap_tokens) * 4
    return [text[i:i + size] for i in range(0, len(text), step) if text[i:i + size].strip()]


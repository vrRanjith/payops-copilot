from pathlib import Path

import pytest

from app.rag.chunking import chunk_markdown, pack_paragraphs, split_sections, tenant_for

DOC = """# Webhooks

Intro paragraph.

## Signatures

Use the raw body.

```python
# this is a comment, not a heading
```

## Retries

Retries happen for 24 hours.
"""


def test_sections_follow_headings_and_ignore_code_comments():
    sections = split_sections(DOC)
    assert [stack for stack, _ in sections] == [["Webhooks"], ["Webhooks", "Signatures"], ["Webhooks", "Retries"]]
    assert "# this is a comment" in sections[1][1]


def test_same_content_gives_same_ids():
    a = chunk_markdown(DOC, "public/x.md", "public")
    b = chunk_markdown(DOC, "public/x.md", "public")
    assert [c.id for c in a] == [c.id for c in b]


def test_editing_one_section_changes_only_that_chunk():
    before = {c.id for c in chunk_markdown(DOC, "public/x.md", "public")}
    after = {c.id for c in chunk_markdown(DOC.replace("24 hours", "3 days"), "public/x.md", "public")}
    assert len(before - after) == 1 and len(after - before) == 1


def test_same_text_in_different_tenants_gets_different_ids():
    a = chunk_markdown(DOC, "tenants/acme/x.md", "acme")
    b = chunk_markdown(DOC, "tenants/globex/x.md", "globex")
    assert not {c.id for c in a} & {c.id for c in b}


def test_paragraphs_are_never_cut():
    body = "\n\n".join(f"Paragraph number {i} " + "word " * 40 for i in range(6))
    for chunk in pack_paragraphs(body, max_tokens=120):
        assert chunk.startswith("Paragraph number")


def test_tenant_comes_from_folder():
    root = Path("data/docs")
    assert tenant_for(root / "public/a.md", root) == "public"
    assert tenant_for(root / "tenants/acme/a.md", root) == "acme"
    with pytest.raises(ValueError):
        tenant_for(root / "random/a.md", root)

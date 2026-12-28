from app.rag.answer import LLMAnswer, citation_errors


def make(**overrides) -> LLMAnswer:
    base = dict(can_answer=True, answer="Call the reconcile endpoint [1].", citations=[1])
    return LLMAnswer(**{**base, **overrides})


def test_valid_answer_has_no_errors():
    assert citation_errors(make(), n_sources=3) == []


def test_empty_answer_rejected():
    assert citation_errors(make(answer="   "), n_sources=3)


def test_missing_citations_rejected():
    assert citation_errors(make(citations=[]), n_sources=3)


def test_out_of_range_citation_rejected():
    assert citation_errors(make(citations=[1, 4]), n_sources=3)


def test_refusal_needs_no_citations():
    assert citation_errors(make(can_answer=False, answer="Not in the docs.", citations=[]), n_sources=3) == []

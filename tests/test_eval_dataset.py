from app.evals.dataset import EvalItem, in_corpus, validate

CORPUS = {"public/stripe-refunds.md": "public", "tenants/acme/runbook.md": "acme",
          "tenants/globex/runbook.md": "globex"}


def item(**overrides) -> EvalItem:
    base = dict(id="q1", question="How long do refunds take?", tenant_id="acme", type="lookup",
                expected_sources=["public/stripe-refunds.md"], reference_answer="5-10 business days.")
    return EvalItem(**{**base, **overrides})


def test_valid_items_pass():
    assert validate([item(), item(id="q2", question="Acme runbook?", expected_sources=["tenants/acme/runbook.md"])],
                    CORPUS) == []


def test_duplicate_id_and_question_caught():
    problems = validate([item(), item()], CORPUS)
    assert any("duplicate id" in p for p in problems)
    assert any("duplicate question" in p for p in problems)


def test_missing_source_caught():
    assert validate([item(expected_sources=["public/nope.md"])], CORPUS)


def test_other_tenants_source_caught():
    assert validate([item(expected_sources=["tenants/globex/runbook.md"])], CORPUS)


def test_answerable_needs_reference_answer():
    assert validate([item(reference_answer="")], CORPUS)


def test_refuse_types_must_have_no_sources():
    assert validate([item(type="cross_tenant")], CORPUS)
    assert validate([item(type="unanswerable", expected_sources=[], reference_answer="")], CORPUS) == []


def test_in_corpus_drops_items_whose_docs_are_missing():
    items = [item(), item(id="q2", question="x?", expected_sources=["public/not-in-ci.md"]),
             item(id="u1", question="y?", type="unanswerable", expected_sources=[], reference_answer="")]
    assert [i.id for i in in_corpus(items, CORPUS)] == ["q1", "u1"]

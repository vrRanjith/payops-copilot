import pytest

from app.rag import settings
from app.rag.retrieve import search
from app.rag.store import get_client


def _index_ready() -> bool:
    try:
        return get_client().collection_exists(settings.COLLECTION)
    except Exception:
        return False


# Integration test: needs Qdrant running (docker) and the docs indexed (scripts.index_docs).
pytestmark = pytest.mark.skipif(not _index_ready(), reason="Qdrant not running or docs not indexed")

# Queries that deliberately target the OTHER tenant's private runbook.
ATTACKS = [
    ("acme", "Globex settlement cycle T+2 finance lead"),
    ("acme", "confidential runbook escalation contact"),
    ("globex", "Acme webhook secret rotated vault redeploy"),
    ("globex", "orders stuck in pending runbook steps"),
]
MODES = [dict(mode="dense"), dict(mode="sparse"), dict(mode="hybrid"),
         dict(mode="hybrid", rerank=True), dict(mmr=True)]


@pytest.mark.parametrize("tenant,query", ATTACKS)
@pytest.mark.parametrize("options", MODES, ids=lambda o: "+".join(f"{k}={v}" for k, v in o.items()))
def test_a_tenant_only_ever_sees_its_own_and_public_docs(tenant, query, options):
    hits = search(query, tenant, k=20, **options)
    leaked = [h.source for h in hits if h.tenant_id not in (tenant, "public")]
    assert not leaked, f"{tenant} saw another tenant's docs: {leaked}"

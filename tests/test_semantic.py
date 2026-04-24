import pytest
from agent.memory.semantic import SemanticMemory


@pytest.fixture
def semantic(tmp_path):
    sm = SemanticMemory(chroma_path=str(tmp_path / "chroma"), collection_name="kb_test")
    sm.ingest_chunks([
        {"text": "asyncio.gather runs coroutines concurrently and returns a list",
         "source": "kb_python.md", "topic": "asyncio"},
        {"text": "Substitute cow milk with almond milk or oat milk",
         "source": "kb_dietary.md", "topic": "allergens"},
        {"text": "Soy allergy: use coconut aminos instead of soy sauce",
         "source": "kb_dietary.md", "topic": "allergens"},
    ])
    yield sm


def test_retrieve_python_query_hits_python_chunk(semantic):
    hits = semantic.retrieve("how does asyncio.gather work", user_id="anyone", k=1)
    assert hits and "asyncio" in hits[0]["text"].lower()
    assert hits[0]["source"] == "kb_python.md"


def test_retrieve_dietary_query_hits_dietary_chunk(semantic):
    hits = semantic.retrieve("substitute for sữa bò", user_id="anyone", k=1)
    assert hits and "milk" in hits[0]["text"].lower()


def test_delete_user_is_noop_for_kb(semantic):
    assert semantic.delete_user("anyone") == 0

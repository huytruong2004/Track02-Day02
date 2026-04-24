import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from agent.orchestrator import Agent
from agent.memory.long_term import LongTermProfile
from agent.memory.episodic import EpisodicMemory
from agent.memory.semantic import SemanticMemory
from agent.extraction import Extraction


@pytest.fixture
def real_backends(tmp_path, redis_client):
    episodic = EpisodicMemory(
        episodic_dir=str(tmp_path), chroma_path=str(tmp_path / "chroma")
    )
    long_term = LongTermProfile(redis_url=None, _client=redis_client, episodic=episodic)
    semantic = SemanticMemory(chroma_path=str(tmp_path / "chroma2"),
                               collection_name="kb_conflict_test")
    yield {"long_term": long_term, "episodic": episodic, "semantic": semantic}
    long_term.delete_user("test_conflict_e2e")
    episodic.delete_user("test_conflict_e2e")


def test_allergy_conflict_overwrites_and_audits(real_backends):
    extraction_seq = [
        Extraction(profile_updates={"allergy": "sữa bò"}),
        Extraction(profile_updates={"allergy": "đậu nành"}),
    ]
    structured = MagicMock()
    structured.invoke = MagicMock(side_effect=extraction_seq)
    llm = MagicMock()
    llm.invoke = MagicMock(side_effect=[
        AIMessage(content="Đã ghi nhận."),
        AIMessage(content="Đã cập nhật."),
    ])
    agent = Agent(
        user_id="test_conflict_e2e",
        backends=real_backends,
        llm=llm,
        structured_llm=structured,
    )
    agent.send("Tôi dị ứng sữa bò.")
    agent.send("À nhầm, tôi dị ứng đậu nành chứ không phải sữa bò.")

    profile = real_backends["long_term"].retrieve("anything", user_id="test_conflict_e2e")
    assert profile["profile"]["allergy"] == "đậu nành"

    audits = real_backends["episodic"].retrieve(
        "allergy update", user_id="test_conflict_e2e", k=10
    )
    profile_audits = [a for a in audits if a.get("type") == "profile_update"]
    assert any(a["old"] == "sữa bò" and a["new"] == "đậu nành" for a in profile_audits)

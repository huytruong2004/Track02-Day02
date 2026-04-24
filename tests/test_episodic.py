import pytest
from agent.memory.episodic import EpisodicMemory


@pytest.fixture
def episodic(tmp_path):
    em = EpisodicMemory(
        episodic_dir=str(tmp_path),
        chroma_path=str(tmp_path / "chroma"),
    )
    yield em
    em.delete_user("test_e")


def test_save_appends_jsonl(episodic, tmp_path):
    episodic.save(
        {"task": "fix bug", "trajectory": "tried X", "outcome": "Y worked",
         "reflection": "X fails because", "importance": 0.9},
        user_id="test_e",
    )
    p = tmp_path / "episodes_test_e.jsonl"
    assert p.exists()
    assert p.read_text().strip() != ""


def test_retrieve_returns_similar(episodic):
    episodic.save({"task": "debug API timeout", "outcome": "added retry",
                   "trajectory": "", "reflection": "", "importance": 0.5},
                  user_id="test_e")
    episodic.save({"task": "render frontend chart", "outcome": "fixed CSS",
                   "trajectory": "", "reflection": "", "importance": 0.5},
                  user_id="test_e")
    hits = episodic.retrieve("API call hanging", user_id="test_e", k=1)
    assert len(hits) == 1
    assert "API" in hits[0]["task"] or "timeout" in hits[0]["task"]


def test_delete_user_wipes_file_and_collection(episodic, tmp_path):
    episodic.save({"task": "x", "outcome": "y", "trajectory": "", "reflection": "",
                   "importance": 0.1}, user_id="test_e")
    episodic.delete_user("test_e")
    assert not (tmp_path / "episodes_test_e.jsonl").exists()
    assert episodic.retrieve("anything", user_id="test_e") == []


def test_profile_update_audit_entry_stored(episodic):
    episodic.save(
        {"type": "profile_update", "key": "allergy",
         "old": "sữa bò", "new": "đậu nành", "importance": 0.8},
        user_id="test_e",
    )
    hits = episodic.retrieve("allergy update", user_id="test_e", k=5)
    assert any(h.get("type") == "profile_update" and h.get("new") == "đậu nành" for h in hits)

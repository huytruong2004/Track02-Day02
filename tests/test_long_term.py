from agent.memory.long_term import LongTermProfile


def test_save_and_retrieve_profile(redis_client):
    m = LongTermProfile(redis_url=None, _client=redis_client)
    m.save({"profile_updates": {"name": "Linh", "language": "Vietnamese"}}, user_id="test_a")
    out = m.retrieve(query="anything", user_id="test_a")
    assert out["profile"]["name"] == "Linh"
    assert out["profile"]["language"] == "Vietnamese"
    assert out["facts"] == set()


def test_save_facts_creates_set(redis_client):
    m = LongTermProfile(redis_url=None, _client=redis_client)
    m.save({"new_facts": ["likes Python", "studies ML"]}, user_id="test_b")
    out = m.retrieve(query="x", user_id="test_b")
    assert "likes Python" in out["facts"]
    assert "studies ML" in out["facts"]


def test_ttl_set_on_profile(redis_client):
    m = LongTermProfile(redis_url=None, _client=redis_client)
    m.save({"profile_updates": {"name": "X"}}, user_id="test_ttl")
    ttl = redis_client.ttl("user:test_ttl:profile")
    assert ttl > 0
    assert ttl <= 90 * 86400


def test_delete_user_wipes_keys(redis_client):
    m = LongTermProfile(redis_url=None, _client=redis_client)
    m.save({"profile_updates": {"name": "X"}, "new_facts": ["f1"]}, user_id="test_del")
    deleted = m.delete_user("test_del")
    assert deleted >= 2
    assert redis_client.exists("user:test_del:profile") == 0
    assert redis_client.exists("user:test_del:facts") == 0


from agent.memory.episodic import EpisodicMemory


def test_conflict_creates_audit_entry(redis_client, tmp_path):
    episodic = EpisodicMemory(
        episodic_dir=str(tmp_path), chroma_path=str(tmp_path / "chroma")
    )
    long_term = LongTermProfile(redis_url=None, _client=redis_client, episodic=episodic)
    long_term.save({"profile_updates": {"allergy": "sữa bò"}}, user_id="test_conflict")
    long_term.save({"profile_updates": {"allergy": "đậu nành"}}, user_id="test_conflict")
    out = long_term.retrieve("anything", user_id="test_conflict")
    assert out["profile"]["allergy"] == "đậu nành"
    hits = episodic.retrieve("allergy update", user_id="test_conflict", k=5)
    audits = [h for h in hits if h.get("type") == "profile_update"]
    assert any(a["old"] == "sữa bò" and a["new"] == "đậu nành" for a in audits)
    episodic.delete_user("test_conflict")

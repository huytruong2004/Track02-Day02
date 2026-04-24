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

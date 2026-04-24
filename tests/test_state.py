from agent.state import MemoryState, new_state


def test_new_state_defaults():
    s: MemoryState = new_state(user_id="demo_user")
    assert s["user_id"] == "demo_user"
    assert s["messages"] == []
    assert s["short_summary"] == ""
    assert s["user_profile"] == {}
    assert s["user_facts"] == []
    assert s["episodes"] == []
    assert s["semantic_hits"] == []
    assert s["last_extraction"] == {}
    assert s["turn_count"] == 0
    assert s["use_memory"] is True
    assert s["memory_budget"] > 0


def test_new_state_no_memory_mode():
    s = new_state(user_id="x", use_memory=False)
    assert s["use_memory"] is False

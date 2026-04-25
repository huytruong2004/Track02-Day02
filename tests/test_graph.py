from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage, AIMessage
from agent.state import new_state
from agent.extraction import Extraction
from agent.graph import (
    retrieve_node, llm_node, extract_node, save_node,
)


class FakeMem:
    def __init__(self, retrieve_value):
        self.retrieve_value = retrieve_value
        self.saved = []
    def retrieve(self, q, *, user_id, k=3): return self.retrieve_value
    def save(self, item, *, user_id): self.saved.append(item)
    def delete_user(self, uid): return 0


def test_retrieve_node_fills_state():
    backends = {
        "long_term": FakeMem({"profile": {"name": "Linh"}, "facts": {"likes Python"}}),
        "episodic":  FakeMem([{"task": "t", "outcome": "o"}]),
        "semantic":  FakeMem([{"text": "hi", "source": "s"}]),
    }
    state = new_state(user_id="u")
    state["messages"] = [HumanMessage(content="hello")]
    out = retrieve_node(state, backends=backends)
    assert out["user_profile"] == {"name": "Linh"}
    assert "likes Python" in out["user_facts"]
    assert out["episodes"][0]["task"] == "t"
    assert out["semantic_hits"][0]["text"] == "hi"


def test_retrieve_node_skips_when_use_memory_false():
    backends = {"long_term": FakeMem({"profile": {"x": "y"}, "facts": set()}),
                "episodic": FakeMem([]), "semantic": FakeMem([])}
    state = new_state(user_id="u", use_memory=False)
    state["messages"] = [HumanMessage(content="x")]
    out = retrieve_node(state, backends=backends)
    assert out["user_profile"] == {}
    assert out["episodes"] == []
    assert out["semantic_hits"] == []


def test_llm_node_appends_assistant_message():
    state = new_state(user_id="u")
    state["messages"] = [HumanMessage(content="hi")]
    state["__system_msg__"] = "system body"
    fake_llm = MagicMock()
    fake_llm.invoke.return_value = AIMessage(content="hello back")
    out = llm_node(state, llm=fake_llm)
    assert out["messages"][-1].content == "hello back"


def test_extract_node_stores_extraction():
    state = new_state(user_id="u")
    state["messages"] = [HumanMessage(content="I like Python"),
                         AIMessage(content="Cool")]
    fake_struct = MagicMock()
    fake_struct.invoke.return_value = Extraction(profile_updates={"language": "Python"})
    out = extract_node(state, structured_llm=fake_struct)
    assert out["last_extraction"]["profile_updates"]["language"] == "Python"


def test_save_node_writes_to_long_term_when_complete():
    backends = {"long_term": FakeMem({}), "episodic": FakeMem([]), "semantic": FakeMem([])}
    state = new_state(user_id="u")
    state["messages"] = [HumanMessage(content="x"), AIMessage(content="ok.")]
    state["last_extraction"] = {"profile_updates": {"name": "Linh"}}
    state["turn_count"] = 1
    save_node(state, backends=backends)
    assert backends["long_term"].saved == [{"profile_updates": {"name": "Linh"}, "new_facts": []}]


def test_save_node_completes_when_user_signals_thanks():
    """User saying 'cảm ơn' triggers save even if assistant ends with '?'."""
    backends = {"long_term": FakeMem({}), "episodic": FakeMem([]), "semantic": FakeMem([])}
    state = new_state(user_id="u")
    state["messages"] = [HumanMessage(content="Cảm ơn nhé"),
                         AIMessage(content="Bạn còn cần gì khác không?")]
    state["last_extraction"] = {"profile_updates": {"name": "Linh"}}
    state["turn_count"] = 1
    save_node(state, backends=backends)
    assert backends["long_term"].saved == [
        {"profile_updates": {"name": "Linh"}, "new_facts": []}
    ]


def test_save_node_skips_when_assistant_asks_and_user_silent():
    """Assistant ends with '?' and user gives no done-signal → defer until pity flush."""
    backends = {"long_term": FakeMem({}), "episodic": FakeMem([]), "semantic": FakeMem([])}
    state = new_state(user_id="u")
    state["messages"] = [HumanMessage(content="Còn gì nữa không"),
                         AIMessage(content="Bạn dùng Python hay Go?")]
    state["last_extraction"] = {"profile_updates": {"name": "Linh"}}
    state["turn_count"] = 1
    save_node(state, backends=backends)
    assert backends["long_term"].saved == []


def test_save_node_skips_when_use_memory_false():
    backends = {"long_term": FakeMem({}), "episodic": FakeMem([]), "semantic": FakeMem([])}
    state = new_state(user_id="u", use_memory=False)
    state["messages"] = [HumanMessage(content="x"), AIMessage(content="ok.")]
    state["last_extraction"] = {"profile_updates": {"name": "Linh"}}
    save_node(state, backends=backends)
    assert backends["long_term"].saved == []

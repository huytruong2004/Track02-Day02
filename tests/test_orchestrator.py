from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from agent.orchestrator import Agent
from agent.extraction import Extraction


def _make_agent():
    backends = {
        "long_term": MagicMock(retrieve=MagicMock(return_value={"profile": {}, "facts": set()}),
                                save=MagicMock(), delete_user=MagicMock(return_value=2)),
        "episodic":  MagicMock(retrieve=MagicMock(return_value=[]),
                                save=MagicMock(), delete_user=MagicMock(return_value=1)),
        "semantic":  MagicMock(retrieve=MagicMock(return_value=[]),
                                save=MagicMock(), delete_user=MagicMock(return_value=0)),
    }
    llm = MagicMock(invoke=MagicMock(return_value=AIMessage(content="hi back")))
    struct = MagicMock(invoke=MagicMock(return_value=Extraction()))
    return Agent(user_id="u", backends=backends, llm=llm, structured_llm=struct)


def test_agent_send_returns_assistant_text():
    a = _make_agent()
    out = a.send("hello")
    assert out == "hi back"


def test_agent_forget_calls_all_backends():
    a = _make_agent()
    summary = a.forget()
    assert summary["long_term"] == 2
    assert summary["episodic"] == 1
    assert summary["semantic"] == 0


def test_agent_send_no_memory_mode_skips_writes():
    a = _make_agent()
    a.use_memory = False
    a.state["use_memory"] = False
    a.send("hi")
    assert a.backends["long_term"].save.called is False

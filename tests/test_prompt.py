from langchain_core.messages import HumanMessage, AIMessage
from agent.prompt import build_prompt, SECTION_PRIORITIES
from agent.state import new_state


def test_priority_order():
    assert SECTION_PRIORITIES["user_profile"] < SECTION_PRIORITIES["recent_turns"]
    assert SECTION_PRIORITIES["recent_turns"] < SECTION_PRIORITIES["short_summary"]
    assert SECTION_PRIORITIES["short_summary"] < SECTION_PRIORITIES["episodes"]
    assert SECTION_PRIORITIES["episodes"] < SECTION_PRIORITIES["semantic"]


def test_build_prompt_has_all_sections_when_under_budget():
    state = new_state(user_id="u")
    state["user_profile"] = {"name": "Linh", "language": "Vietnamese"}
    state["episodes"] = [{"task": "fix bug", "outcome": "ok", "reflection": ""}]
    state["semantic_hits"] = [{"text": "asyncio info", "source": "kb_python.md"}]
    state["short_summary"] = "user discussed pasta"
    state["messages"] = [HumanMessage(content="hi"), AIMessage(content="hello")]
    sys_msg, remaining = build_prompt(state, current_user_input="ok", budget=12_000)
    body = sys_msg.content
    assert "[USER PROFILE]" in body
    assert "Linh" in body
    assert "[KNOWLEDGE]" in body
    assert "asyncio info" in body
    assert "[RELEVANT EPISODES]" in body
    assert "[CONVERSATION SUMMARY]" in body
    assert "user discussed pasta" in body
    assert remaining > 0


def test_build_prompt_evicts_semantic_first_under_tight_budget():
    state = new_state(user_id="u")
    state["user_profile"] = {"name": "Linh"}
    state["episodes"] = [{"task": "t", "outcome": "o", "reflection": ""}]
    state["semantic_hits"] = [{"text": "X" * 8000, "source": "kb_python.md"}]
    sys_msg, remaining = build_prompt(state, current_user_input="ok", budget=500)
    assert "Linh" in sys_msg.content
    assert "X" * 8000 not in sys_msg.content

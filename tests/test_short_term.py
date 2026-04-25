from langchain_core.messages import HumanMessage, AIMessage
from agent.memory.short_term import ShortTermMemory


def test_window_keeps_last_n():
    m = ShortTermMemory(window=4, summary_token_threshold=10_000)
    msgs = []
    for i in range(10):
        msgs.append(HumanMessage(content=f"u{i}"))
        msgs.append(AIMessage(content=f"a{i}"))
    kept, summary = m.compact(msgs, prior_summary="")
    assert len(kept) <= 4 * 2
    assert summary == ""


def test_compact_triggers_summary_on_message_count():
    """Even with low token count, exceeding the message-count threshold should summarize."""
    called = {}

    def fake_summarize(prior, dropped):
        called["yes"] = True
        return "MSG-COUNT-SUMMARY"

    m = ShortTermMemory(
        window=4,
        summary_token_threshold=1_000_000,
        summary_message_threshold=20,
        summarizer=fake_summarize,
    )
    msgs = []
    for i in range(15):
        msgs.append(HumanMessage(content=f"u{i}"))
        msgs.append(AIMessage(content=f"a{i}"))
    kept, summary = m.compact(msgs, prior_summary="prior")
    assert called.get("yes") is True
    assert summary == "MSG-COUNT-SUMMARY"
    assert len(kept) <= 4 * 2


def test_compact_triggers_summary_when_over_threshold():
    called = {}

    def fake_summarize(prior, dropped):
        called["yes"] = True
        return "PRIOR+SUMMARY"

    m = ShortTermMemory(window=2, summary_token_threshold=1, summarizer=fake_summarize)
    msgs = [HumanMessage(content="long " * 100), AIMessage(content="ok " * 100)] * 5
    kept, summary = m.compact(msgs, prior_summary="old")
    assert called.get("yes") is True
    assert summary == "PRIOR+SUMMARY"
    assert len(kept) <= 2 * 2

from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage, AIMessage
from agent.summarizer import make_llm_summarizer


def test_make_llm_summarizer_calls_llm_with_dropped_text():
    llm = MagicMock()
    llm.invoke = MagicMock(return_value=AIMessage(content="SUMMARY"))
    summarize = make_llm_summarizer(llm)
    out = summarize("prior", [HumanMessage(content="a"), AIMessage(content="b")])
    assert out == "SUMMARY"
    args, _ = llm.invoke.call_args
    rendered = str(args[0])
    assert "prior" in rendered
    assert "a" in rendered

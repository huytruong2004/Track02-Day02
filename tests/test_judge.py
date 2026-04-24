from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from benchmark.judge import judge_pair, JudgeResult


def test_judge_pair_returns_scores_and_pass():
    fake_llm = MagicMock()
    fake_llm.invoke = MagicMock(return_value=AIMessage(
        content='{"relevance_no_memory": 2, "relevance_with_memory": 5, '
                '"pass": true, "reason": "with-mem recalls Linh"}'
    ))
    res = judge_pair(
        scenario={"name": "x", "expected": {"contains_any": ["Linh"]}},
        no_mem_reply="I don't know your name",
        with_mem_reply="Your name is Linh",
        llm=fake_llm,
    )
    assert isinstance(res, JudgeResult)
    assert res.relevance_with_memory == 5
    assert res.passed is True


def test_judge_pair_handles_bad_json():
    fake_llm = MagicMock()
    fake_llm.invoke = MagicMock(return_value=AIMessage(content="not json"))
    res = judge_pair(scenario={"name": "x", "expected": {}},
                     no_mem_reply="a", with_mem_reply="b", llm=fake_llm)
    assert res.passed is False
    assert res.relevance_with_memory == 0

from unittest.mock import MagicMock
from benchmark.runner import run_scenario, ScenarioResult
from benchmark.judge import JudgeResult


def _agent_returning(replies):
    a = MagicMock()
    a.send = MagicMock(side_effect=replies)
    return a


def test_run_scenario_runs_both_arms_and_records_replies():
    sc = {"id": 99, "name": "test", "category": "profile_recall",
          "steps": [{"action": "send", "text": "hi"},
                    {"action": "send", "text": "what's my name"}],
          "expected": {"contains_any": ["Linh"]}}
    no_agent = _agent_returning(["I don't know", "Still don't know"])
    yes_agent = _agent_returning(["Hello Linh", "You said Linh"])
    res = run_scenario(sc,
                       no_mem_factory=lambda: no_agent,
                       with_mem_factory=lambda: yes_agent,
                       judge_fn=lambda **kw: JudgeResult(2, 5, True, "ok"))
    assert isinstance(res, ScenarioResult)
    assert res.passed is True
    assert res.no_mem_replies == ["I don't know", "Still don't know"]
    assert res.with_mem_replies == ["Hello Linh", "You said Linh"]
    assert no_agent.send.call_count == 2
    assert yes_agent.send.call_count == 2


def test_restart_action_creates_new_agent_for_with_mem_only():
    sc = {"id": 100, "name": "session", "category": "profile_recall",
          "steps": [{"action": "send", "text": "I like Python"},
                    {"action": "restart_agent"},
                    {"action": "send", "text": "suggest a script"}],
          "expected": {}}
    a1 = _agent_returning(["ok"])
    a2 = _agent_returning(["sure, here's Python"])
    no = _agent_returning(["x", "y"])
    factory_calls = {"n": 0}

    def with_mem_factory():
        factory_calls["n"] += 1
        return a1 if factory_calls["n"] == 1 else a2

    res = run_scenario(sc,
                       no_mem_factory=lambda: no,
                       with_mem_factory=with_mem_factory,
                       judge_fn=lambda **kw: JudgeResult(3, 4, True, ""))
    assert factory_calls["n"] == 2
    assert res.with_mem_replies == ["ok", "sure, here's Python"]

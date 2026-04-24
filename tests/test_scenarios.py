from benchmark.scenarios import SCENARIOS, CATEGORIES


def test_ten_scenarios():
    assert len(SCENARIOS) == 10


def test_required_categories_covered():
    cats = {s["category"] for s in SCENARIOS}
    assert "profile_recall" in cats
    assert "conflict_update" in cats
    assert "episodic_recall" in cats
    assert "semantic_retrieval" in cats
    assert "trim_budget" in cats


def test_each_scenario_has_steps_and_assertion():
    for s in SCENARIOS:
        assert s["id"] and s["name"] and s["category"]
        assert s["steps"] and isinstance(s["steps"], list)
        assert "expected" in s

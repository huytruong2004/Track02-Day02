from agent.extraction import Extraction, Episode, extract_with_retry


class _Stub:
    """Mocks a `with_structured_output(Extraction)` runnable."""

    def __init__(self, sequence):
        self.sequence = list(sequence)
        self.calls = 0

    def invoke(self, msgs):
        assert isinstance(msgs, list), "structured_llm.invoke expects a list of messages"
        self.calls += 1
        item = self.sequence.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def test_extraction_schema_round_trip():
    e = Extraction(
        profile_updates={"allergy": "đậu nành"},
        new_facts=["likes Python"],
        episode=Episode(task="x", trajectory="y", outcome="z",
                         reflection="w", importance=0.5),
    )
    assert e.profile_updates["allergy"] == "đậu nành"
    assert e.episode and e.episode.importance == 0.5


def test_extract_with_retry_passes_first_try():
    stub = _Stub([Extraction(profile_updates={"name": "Linh"})])
    out = extract_with_retry(stub, user_text="hi", assistant_text="hello")
    assert out.profile_updates["name"] == "Linh"
    assert stub.calls == 1


def test_extract_with_retry_recovers_on_first_failure():
    stub = _Stub([ValueError("bad json"), Extraction(new_facts=["x"])])
    out = extract_with_retry(stub, user_text="u", assistant_text="a")
    assert out.new_facts == ["x"]
    assert stub.calls == 2


def test_extract_with_retry_returns_empty_on_double_failure():
    stub = _Stub([ValueError("fail1"), ValueError("fail2")])
    out = extract_with_retry(stub, user_text="u", assistant_text="a")
    assert out.profile_updates == {}
    assert out.new_facts == []
    assert out.episode is None
    assert stub.calls == 2

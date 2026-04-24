from agent.tokens import count_tokens, fits_in_budget


def test_count_tokens_basic():
    assert count_tokens("") == 0
    assert count_tokens("hello world") > 0
    assert count_tokens("hello world") < 10


def test_count_tokens_list():
    assert count_tokens(["foo", "bar"]) == count_tokens("foo") + count_tokens("bar")


def test_fits_in_budget():
    assert fits_in_budget("hi", 100)
    assert not fits_in_budget("hi" * 5000, 10)

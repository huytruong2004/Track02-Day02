from agent.memory.base import BaseMemory


class _FakeMemory:
    def __init__(self):
        self.saved = []
        self.deleted = []

    def retrieve(self, query, *, user_id, k=3):
        return [{"q": query, "u": user_id, "k": k}]

    def save(self, item, *, user_id):
        self.saved.append((item, user_id))

    def delete_user(self, user_id):
        self.deleted.append(user_id)
        return 1


def test_fake_implements_protocol():
    fake: BaseMemory = _FakeMemory()
    assert fake.retrieve("hello", user_id="u", k=2) == [{"q": "hello", "u": "u", "k": 2}]
    fake.save({"a": 1}, user_id="u")
    assert fake.delete_user("u") == 1

import pytest
import redis
from agent.config import REDIS_URL


@pytest.fixture
def redis_client():
    r = redis.from_url(REDIS_URL)
    for key in r.scan_iter("user:test_*"):
        r.delete(key)
    yield r
    for key in r.scan_iter("user:test_*"):
        r.delete(key)

import agent.config as cfg


def test_config_constants():
    assert cfg.USER_ID == "demo_user"
    assert cfg.MEMORY_BUDGET >= 1000
    assert cfg.TTL_PROFILE_DAYS == 90
    assert cfg.TTL_FACTS_DAYS == 30
    assert cfg.TTL_SESSIONS_DAYS == 7
    assert cfg.OPENAI_MODEL  # non-empty
    assert cfg.REDIS_URL.startswith("redis://")

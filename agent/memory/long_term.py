"""Long-term profile in Redis. Hash for scalars, Set for facts, List for sessions."""
import redis
from agent.config import (
    REDIS_URL,
    TTL_PROFILE_DAYS,
    TTL_FACTS_DAYS,
    TTL_SESSIONS_DAYS,
)

_DAY = 86400


class LongTermProfile:
    def __init__(self, redis_url: str | None = REDIS_URL, _client=None, episodic=None):
        self.r = _client or redis.from_url(redis_url)
        self.episodic = episodic

    def _profile_key(self, uid: str) -> str:
        return f"user:{uid}:profile"

    def _facts_key(self, uid: str) -> str:
        return f"user:{uid}:facts"

    def _sessions_key(self, uid: str) -> str:
        return f"user:{uid}:sessions"

    def retrieve(self, query: str, *, user_id: str, k: int = 3) -> dict:
        raw_profile = self.r.hgetall(self._profile_key(user_id)) or {}
        profile = {
            (k.decode() if isinstance(k, bytes) else k):
            (v.decode() if isinstance(v, bytes) else v)
            for k, v in raw_profile.items()
        }
        facts_raw = self.r.smembers(self._facts_key(user_id)) or set()
        facts = {f.decode() if isinstance(f, bytes) else f for f in facts_raw}
        return {"profile": profile, "facts": facts}

    def save(self, item: dict, *, user_id: str) -> None:
        for key, new_val in item.get("profile_updates", {}).items():
            old_raw = self.r.hget(self._profile_key(user_id), key)
            old = old_raw.decode() if isinstance(old_raw, bytes) else old_raw
            if old and old != new_val and self.episodic is not None:
                self.episodic.save(
                    {
                        "type": "profile_update",
                        "key": key,
                        "old": old,
                        "new": new_val,
                        "importance": 0.8,
                    },
                    user_id=user_id,
                )
            self.r.hset(self._profile_key(user_id), key, new_val)
        if item.get("profile_updates"):
            self.r.expire(self._profile_key(user_id), TTL_PROFILE_DAYS * _DAY)
        for fact in item.get("new_facts", []):
            self.r.sadd(self._facts_key(user_id), fact)
        if item.get("new_facts"):
            self.r.expire(self._facts_key(user_id), TTL_FACTS_DAYS * _DAY)
        if sid := item.get("session_id"):
            self.r.lpush(self._sessions_key(user_id), sid)
            self.r.ltrim(self._sessions_key(user_id), 0, 19)
            self.r.expire(self._sessions_key(user_id), TTL_SESSIONS_DAYS * _DAY)

    def delete_user(self, user_id: str) -> int:
        keys = [self._profile_key(user_id), self._facts_key(user_id), self._sessions_key(user_id)]
        return self.r.delete(*keys)

from typing import TypedDict, Any
from langchain_core.messages import BaseMessage
from agent.config import MEMORY_BUDGET


class MemoryState(TypedDict):
    user_id: str
    messages: list[BaseMessage]
    short_summary: str
    user_profile: dict[str, str]
    user_facts: list[str]
    episodes: list[dict[str, Any]]
    semantic_hits: list[dict[str, Any]]
    memory_budget: int
    last_extraction: dict[str, Any]
    turn_count: int
    use_memory: bool


def new_state(*, user_id: str, use_memory: bool = True) -> MemoryState:
    return MemoryState(
        user_id=user_id,
        messages=[],
        short_summary="",
        user_profile={},
        user_facts=[],
        episodes=[],
        semantic_hits=[],
        memory_budget=MEMORY_BUDGET,
        last_extraction={},
        turn_count=0,
        use_memory=use_memory,
    )

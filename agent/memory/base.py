from typing import Protocol, Any, runtime_checkable


@runtime_checkable
class BaseMemory(Protocol):
    """Common interface for every memory backend."""

    def retrieve(self, query: str, *, user_id: str, k: int = 3) -> Any: ...
    def save(self, item: dict, *, user_id: str) -> None: ...
    def delete_user(self, user_id: str) -> int: ...

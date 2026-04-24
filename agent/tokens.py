"""Real tiktoken-based token counting (cl100k_base)."""
import tiktoken
from typing import Iterable

_ENC = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str | Iterable[str]) -> int:
    if isinstance(text, str):
        return len(_ENC.encode(text))
    return sum(count_tokens(t) for t in text)


def fits_in_budget(text: str | Iterable[str], budget: int) -> bool:
    return count_tokens(text) <= budget

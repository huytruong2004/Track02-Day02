"""Short-term: sliding window + LLM summary of dropped turns."""
from typing import Callable
from langchain_core.messages import BaseMessage
from agent.tokens import count_tokens


def _default_summarizer(prior: str, dropped: list[BaseMessage]) -> str:
    text = "\n".join(f"{m.type}: {m.content}" for m in dropped)
    head = (text[:400] + "...") if len(text) > 400 else text
    return (prior + "\n" + head).strip()


class ShortTermMemory:
    """Implements BaseMemory.retrieve/save/delete_user trivially.

    The non-trivial work is `compact()`, which is called by the prompt
    builder when the live message list grows beyond `summary_token_threshold`.
    """

    def __init__(
        self,
        window: int = 8,
        summary_token_threshold: int = 12_000,
        summary_message_threshold: int = 20,
        summarizer: Callable[[str, list[BaseMessage]], str] | None = None,
    ):
        self.window = window
        self.summary_token_threshold = summary_token_threshold
        self.summary_message_threshold = summary_message_threshold
        self.summarizer = summarizer or _default_summarizer

    def retrieve(self, query, *, user_id, k=3):
        return []

    def save(self, item, *, user_id):
        return None

    def delete_user(self, user_id):
        return 0

    def compact(
        self, messages: list[BaseMessage], prior_summary: str
    ) -> tuple[list[BaseMessage], str]:
        msg_token_count = count_tokens([m.content for m in messages])
        keep_count = self.window * 2
        over_tokens = msg_token_count > self.summary_token_threshold
        over_count = len(messages) > self.summary_message_threshold
        if not (over_tokens or over_count):
            return messages[-keep_count:], prior_summary
        dropped = messages[:-keep_count] if len(messages) > keep_count else messages
        kept = messages[-keep_count:] if len(messages) > keep_count else []
        new_summary = self.summarizer(prior_summary, dropped)
        return kept, new_summary

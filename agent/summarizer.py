"""Real LLM summarizer for ShortTermMemory.compact()."""
from langchain_core.messages import HumanMessage, BaseMessage

PROMPT = (
    "Summarize the following conversation history into ≤120 words. "
    "Preserve user preferences, decisions, and unresolved questions. "
    "Drop pleasantries.\n\nPRIOR SUMMARY:\n{prior}\n\nDROPPED TURNS:\n{dropped}"
)


def make_llm_summarizer(llm):
    def summarize(prior: str, dropped: list[BaseMessage]) -> str:
        text = "\n".join(f"{m.type}: {m.content}" for m in dropped)
        msg = HumanMessage(content=PROMPT.format(prior=prior or "(none)", dropped=text))
        out = llm.invoke([msg])
        return out.content if hasattr(out, "content") else str(out)
    return summarize

"""Agent: holds backends + state + graph; exposes send() and forget()."""
from langchain_core.messages import HumanMessage
from agent.state import new_state
from agent.graph import build_graph
from agent.memory.short_term import ShortTermMemory


class Agent:
    def __init__(self, *, user_id, backends, llm, structured_llm,
                 use_memory: bool = True, short_term: ShortTermMemory | None = None):
        self.user_id = user_id
        self.backends = backends
        self.llm = llm
        self.structured_llm = structured_llm
        self.use_memory = use_memory
        if short_term is None:
            try:
                from agent.summarizer import make_llm_summarizer
                summarizer = make_llm_summarizer(llm)
            except Exception:
                summarizer = None
            short_term = ShortTermMemory(
                window=8,
                summary_token_threshold=8000,
                summarizer=summarizer,
            )
        self.short_term = short_term
        self.graph = build_graph(
            backends=backends, llm=llm, structured_llm=structured_llm,
            short_term=self.short_term,
        )
        self.state = new_state(user_id=user_id, use_memory=use_memory)

    def send(self, text: str) -> str:
        if not self.use_memory:
            self.state["messages"] = [HumanMessage(content=text)]
            self.state["short_summary"] = ""
        else:
            self.state["messages"] = list(self.state["messages"]) + [HumanMessage(content=text)]
        out_state = self.graph.invoke(self.state)
        self.state.update(out_state)
        return self.state["messages"][-1].content

    def forget(self) -> dict[str, int]:
        return {name: b.delete_user(self.user_id) for name, b in self.backends.items()}

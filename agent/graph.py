"""LangGraph: retrieve → build_prompt → llm → extract → save."""
from concurrent.futures import ThreadPoolExecutor
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from agent.state import MemoryState
from agent.prompt import build_prompt
from agent.extraction import extract_with_retry, Extraction
from agent.config import MEMORY_BUDGET


def _last_user(messages) -> str:
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            return m.content
    return ""


def _last_assistant(messages) -> str:
    for m in reversed(messages):
        if isinstance(m, AIMessage):
            return m.content
    return ""


def retrieve_node(state: MemoryState, *, backends: dict) -> dict:
    if not state.get("use_memory"):
        return {"user_profile": {}, "user_facts": [], "episodes": [], "semantic_hits": []}
    query = _last_user(state["messages"]) or ""
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_lt = pool.submit(backends["long_term"].retrieve, query,
                           user_id=state["user_id"])
        f_ep = pool.submit(backends["episodic"].retrieve, query,
                           user_id=state["user_id"], k=3)
        f_sm = pool.submit(backends["semantic"].retrieve, query,
                           user_id=state["user_id"], k=3)
        lt = f_lt.result()
        ep = f_ep.result()
        sm = f_sm.result()
    return {
        "user_profile": lt.get("profile", {}),
        "user_facts": sorted(lt.get("facts", set())),
        "episodes": ep,
        "semantic_hits": sm,
    }


def build_prompt_node(state: MemoryState, *, short_term=None) -> dict:
    messages = list(state["messages"])
    summary = state.get("short_summary", "")
    if short_term is not None:
        messages, summary = short_term.compact(messages, summary)
    fake_state = dict(state)
    fake_state["messages"] = messages
    fake_state["short_summary"] = summary
    user_input = _last_user(messages) or ""
    sys_msg, remaining = build_prompt(fake_state, current_user_input=user_input,
                                       budget=MEMORY_BUDGET)
    return {"messages": messages,
            "short_summary": summary,
            "__system_msg__": sys_msg.content,
            "memory_budget": remaining}


def llm_node(state: MemoryState, *, llm) -> dict:
    sys = SystemMessage(content=state.get("__system_msg__", ""))
    reply = llm.invoke([sys] + list(state["messages"]))
    if not isinstance(reply, AIMessage):
        reply = AIMessage(content=str(reply.content) if hasattr(reply, "content") else str(reply))
    return {"messages": list(state["messages"]) + [reply],
            "turn_count": state.get("turn_count", 0) + 1}


def extract_node(state: MemoryState, *, structured_llm) -> dict:
    if not state.get("use_memory"):
        return {"last_extraction": {}}
    user_text = _last_user(state["messages"])
    assistant_text = _last_assistant(state["messages"])
    extraction: Extraction = extract_with_retry(
        structured_llm, user_text=user_text, assistant_text=assistant_text
    )
    payload = extraction.model_dump()
    return {"last_extraction": payload}


_USER_DONE_SIGNALS = (
    "cảm ơn", "thanks", "thank you",
    "hiểu rồi", "xong", "được rồi",
    "ok", "okay",
)


def _user_signaled_done(text: str) -> bool:
    t = text.lower()
    return any(sig in t for sig in _USER_DONE_SIGNALS)


def _is_turn_complete(state: MemoryState) -> bool:
    a = _last_assistant(state["messages"])
    if not a:
        return False
    if _user_signaled_done(_last_user(state["messages"])):
        return True
    if not a.rstrip().endswith("?"):
        return True
    return state["turn_count"] % 3 == 0


def save_node(state: MemoryState, *, backends: dict) -> dict:
    if not state.get("use_memory"):
        return {}
    extraction = state.get("last_extraction") or {}
    if not extraction:
        return {}
    if not _is_turn_complete(state):
        return {}
    if extraction.get("profile_updates") or extraction.get("new_facts"):
        backends["long_term"].save(
            {"profile_updates": extraction.get("profile_updates", {}),
             "new_facts": extraction.get("new_facts", [])},
            user_id=state["user_id"],
        )
    if extraction.get("episode"):
        backends["episodic"].save(extraction["episode"], user_id=state["user_id"])
    return {}


def build_graph(*, backends: dict, llm, structured_llm, short_term=None):
    g = StateGraph(MemoryState)
    g.add_node("retrieve_memory", lambda s: retrieve_node(s, backends=backends))
    g.add_node("build_prompt",    lambda s: build_prompt_node(s, short_term=short_term))
    g.add_node("llm",             lambda s: llm_node(s, llm=llm))
    g.add_node("extract_facts",   lambda s: extract_node(s, structured_llm=structured_llm))
    g.add_node("save_memory",     lambda s: save_node(s, backends=backends))
    g.add_edge(START, "retrieve_memory")
    g.add_edge("retrieve_memory", "build_prompt")
    g.add_edge("build_prompt",    "llm")
    g.add_edge("llm",             "extract_facts")
    g.add_edge("extract_facts",   "save_memory")
    g.add_edge("save_memory",     END)
    return g.compile()

"""Interactive REPL: python -m agent.chat"""
from langchain_openai import ChatOpenAI
from agent.config import OPENAI_API_KEY, OPENAI_MODEL, USER_ID
from agent.memory.long_term import LongTermProfile
from agent.memory.episodic import EpisodicMemory
from agent.memory.semantic import SemanticMemory
from agent.extraction import make_structured_llm
from agent.orchestrator import Agent


def make_default_agent() -> Agent:
    episodic = EpisodicMemory()
    long_term = LongTermProfile(episodic=episodic)
    semantic = SemanticMemory()
    llm = ChatOpenAI(model=OPENAI_MODEL, api_key=OPENAI_API_KEY, temperature=0.2)
    structured_llm = make_structured_llm(
        ChatOpenAI(model=OPENAI_MODEL, api_key=OPENAI_API_KEY, temperature=0)
    )
    backends = {"long_term": long_term, "episodic": episodic, "semantic": semantic}
    return Agent(user_id=USER_ID, backends=backends, llm=llm, structured_llm=structured_llm)


def main():
    agent = make_default_agent()
    print("Multi-Memory Agent. Commands: /end, /forget, /state, Ctrl+C.\n")
    try:
        while True:
            try:
                line = input("you> ").strip()
            except EOFError:
                break
            if not line:
                continue
            if line == "/end":
                break
            if line == "/forget":
                summary = agent.forget()
                print(f"deleted: {summary}")
                continue
            if line == "/state":
                print({k: v for k, v in agent.state.items() if k != "messages"})
                continue
            reply = agent.send(line)
            print(f"agent> {reply}\n")
    except KeyboardInterrupt:
        pass
    print("\nbye.")


if __name__ == "__main__":
    main()

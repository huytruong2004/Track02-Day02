"""Run the 10 scenarios twice (no-memory + with-memory), score, write BENCHMARK.md."""
import time
from dataclasses import dataclass, field
from pathlib import Path
from langchain_openai import ChatOpenAI
from agent.config import OPENAI_API_KEY, OPENAI_MODEL, USER_ID, MEMORY_BUDGET
from agent.memory.long_term import LongTermProfile
from agent.memory.episodic import EpisodicMemory
from agent.memory.semantic import SemanticMemory
from agent.extraction import make_structured_llm
from agent.orchestrator import Agent
from benchmark.scenarios import SCENARIOS
from benchmark.judge import judge_pair, JudgeResult


@dataclass
class ScenarioResult:
    id: int
    name: str
    category: str
    no_mem_replies: list[str] = field(default_factory=list)
    with_mem_replies: list[str] = field(default_factory=list)
    judge: JudgeResult | None = None

    @property
    def passed(self) -> bool:
        return self.judge.passed if self.judge else False


def _run_arm(scenario, factory) -> list[str]:
    agent = factory()
    replies = []
    for step in scenario["steps"]:
        if step["action"] == "send":
            replies.append(agent.send(step["text"]))
        elif step["action"] == "restart_agent":
            agent = factory()
    return replies


def run_scenario(scenario, *, no_mem_factory, with_mem_factory,
                 judge_fn=None) -> ScenarioResult:
    no_mem_replies = _run_arm(scenario, no_mem_factory)
    with_mem_replies = _run_arm(scenario, with_mem_factory)
    if judge_fn is None:
        judge_result = JudgeResult(0, 0, False, "no_judge")
    else:
        judge_result = judge_fn(
            scenario=scenario,
            no_mem_reply=no_mem_replies[-1] if no_mem_replies else "",
            with_mem_reply=with_mem_replies[-1] if with_mem_replies else "",
        )
    return ScenarioResult(
        id=scenario["id"], name=scenario["name"], category=scenario["category"],
        no_mem_replies=no_mem_replies, with_mem_replies=with_mem_replies,
        judge=judge_result,
    )


def _make_default_factories():
    """Real backends. Wipes the user's data before each with-memory scenario."""
    llm = ChatOpenAI(model=OPENAI_MODEL, api_key=OPENAI_API_KEY, temperature=0.2)
    judge_llm = ChatOpenAI(model=OPENAI_MODEL, api_key=OPENAI_API_KEY, temperature=0)
    structured = make_structured_llm(
        ChatOpenAI(model=OPENAI_MODEL, api_key=OPENAI_API_KEY, temperature=0)
    )

    def with_mem():
        episodic = EpisodicMemory()
        long_term = LongTermProfile(episodic=episodic)
        semantic = SemanticMemory()
        backends = {"long_term": long_term, "episodic": episodic, "semantic": semantic}
        return Agent(user_id=USER_ID, backends=backends, llm=llm,
                     structured_llm=structured, use_memory=True)

    def no_mem():
        import tempfile
        tmp = tempfile.mkdtemp(prefix="nomem_")
        ep = EpisodicMemory(episodic_dir=tmp, chroma_path=tmp + "/chroma")
        lt = LongTermProfile()
        sm = SemanticMemory()
        return Agent(user_id=USER_ID + "_nomem",
                     backends={"long_term": lt, "episodic": ep, "semantic": sm},
                     llm=llm, structured_llm=structured, use_memory=False)

    def reset_between_scenarios():
        episodic = EpisodicMemory()
        long_term = LongTermProfile(episodic=episodic)
        long_term.delete_user(USER_ID)
        episodic.delete_user(USER_ID)

    return no_mem, with_mem, judge_llm, reset_between_scenarios


def write_report(results: list[ScenarioResult], out_path: Path) -> None:
    passed = sum(r.passed for r in results)
    lines = [
        "# BENCHMARK",
        "",
        f"_Model: `{OPENAI_MODEL}` · Memory budget: {MEMORY_BUDGET} tokens · "
        f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}_",
        "",
        f"**Pass rate: {passed}/{len(results)}**",
        "",
        "## Summary",
        "",
        "| # | Scenario | Category | No-memory result | With-memory result | Pass? |",
        "|---|----------|----------|------------------|---------------------|-------|",
    ]

    def _trim(s: str) -> str:
        s = s.replace("|", "\\|").replace("\n", " ")
        return (s[:80] + "…") if len(s) > 80 else s

    for r in results:
        lines.append(
            f"| {r.id} | {r.name} | {r.category} | "
            f"{_trim(r.no_mem_replies[-1]) if r.no_mem_replies else ''} | "
            f"{_trim(r.with_mem_replies[-1]) if r.with_mem_replies else ''} | "
            f"{'Pass' if r.passed else 'Fail'} |"
        )

    lines += ["", "## Per-scenario detail", ""]
    for r in results:
        lines.append(f"### {r.id}. {r.name}  _({r.category})_")
        lines.append("")
        lines.append("**No-memory transcript:**")
        for reply in r.no_mem_replies:
            lines.append(f"- {reply}")
        lines.append("")
        lines.append("**With-memory transcript:**")
        for reply in r.with_mem_replies:
            lines.append(f"- {reply}")
        if r.judge:
            lines.append("")
            lines.append(f"**Judge:** no-mem {r.judge.relevance_no_memory}/5, "
                         f"with-mem {r.judge.relevance_with_memory}/5 "
                         f"— {r.judge.reason}")
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    no_mem_factory, with_mem_factory, judge_llm, reset = _make_default_factories()
    judge_fn = lambda **kw: judge_pair(**kw, llm=judge_llm)
    results: list[ScenarioResult] = []
    for sc in SCENARIOS:
        print(f"  running scenario {sc['id']}: {sc['name']}")
        reset()
        try:
            r = run_scenario(sc, no_mem_factory=no_mem_factory,
                             with_mem_factory=with_mem_factory, judge_fn=judge_fn)
        except Exception as e:
            print(f"    ERROR: {e}")
            r = ScenarioResult(id=sc["id"], name=sc["name"], category=sc["category"])
        results.append(r)
    out = Path("BENCHMARK.md")
    write_report(results, out)
    passed = sum(r.passed for r in results)
    print(f"\nDone. {passed}/{len(results)} passed. Wrote {out}.")


if __name__ == "__main__":
    main()

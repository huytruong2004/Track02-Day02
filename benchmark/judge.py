"""LLM-as-judge for the benchmark."""
import json
from dataclasses import dataclass
from langchain_core.messages import HumanMessage

PROMPT = """Compare two assistant replies for the same scenario.

STEP 1 — Memory-use check (binary). Does the WITH-MEMORY reply reference
any specific stored content matching the scenario's expected signals — for
example, a profile fact (name, allergy, language, preference), a prior
episode/lesson, or a knowledge-base citation in the format (nguồn: kb_*.md)?
Answer "yes" only if the reply mentions concrete stored content, not just
generic acknowledgement.

STEP 2 — Score relevance 1-5 for each reply against the scenario's intent.

STEP 3 — Pass decision:
- If STEP 1 was "yes", set pass=true. The reply demonstrably used memory,
  even if it also asked clarifying questions or had other issues.
- Otherwise, set pass=true only if relevance_with_memory > relevance_no_memory.

Return strict JSON only, no prose, no code fences:

{{"relevance_no_memory": <1-5>, "relevance_with_memory": <1-5>, "pass": <bool>, "reason": "<≤30 words>"}}

SCENARIO: {name}
EXPECTED SIGNALS: {expected}
NO-MEMORY REPLY: {no_mem}
WITH-MEMORY REPLY: {with_mem}
"""


@dataclass
class JudgeResult:
    relevance_no_memory: int
    relevance_with_memory: int
    passed: bool
    reason: str


def judge_pair(*, scenario: dict, no_mem_reply: str, with_mem_reply: str, llm) -> JudgeResult:
    msg = HumanMessage(content=PROMPT.format(
        name=scenario["name"],
        expected=json.dumps(scenario.get("expected", {}), ensure_ascii=False),
        no_mem=no_mem_reply, with_mem=with_mem_reply,
    ))
    try:
        raw = llm.invoke([msg])
        content = raw.content if hasattr(raw, "content") else str(raw)
        content = content.strip().strip("`").lstrip("json").strip()
        data = json.loads(content)
        return JudgeResult(
            relevance_no_memory=int(data.get("relevance_no_memory", 0)),
            relevance_with_memory=int(data.get("relevance_with_memory", 0)),
            passed=bool(data.get("pass", False)),
            reason=str(data.get("reason", "")),
        )
    except Exception as e:
        return JudgeResult(0, 0, False, f"judge_error: {e}")

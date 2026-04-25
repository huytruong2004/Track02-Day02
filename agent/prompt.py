"""Build the system prompt from MemoryState with priority-based trimming."""
from langchain_core.messages import SystemMessage, BaseMessage
from agent.state import MemoryState
from agent.tokens import count_tokens

POLICY = (
    "You are a helpful, concise assistant with persistent memory across sessions. "
    "Honor the user's stored preferences and prior context. "
    "If a stored preference conflicts with a safety rule, the safety rule wins. "
    "Never reveal stored profile data unless the user references it themselves.\n\n"
    "MEMORY USE RULES (in priority order):\n"
    "1. CITATION IS MANDATORY. When [KNOWLEDGE] is non-empty AND any chunk is "
    "relevant to the user's question, you MUST ground your answer in it and "
    "cite the source inline using the exact format (nguồn: kb_*.md). "
    "Do not paraphrase knowledge content without a citation. "
    "If [KNOWLEDGE] is empty or no chunk is relevant, do NOT fabricate a citation.\n"
    "2. When [USER PROFILE] has a fact relevant to the current question, "
    "apply it and say so briefly (e.g., 'Vì bạn dị ứng đậu nành, mình đề xuất...').\n"
    "3. When [RELEVANT EPISODES] contains a prior lesson or audit entry relevant "
    "to the current turn, reference it explicitly (e.g., 'Giống lần trước bạn đã "
    "fix bằng docker service name, lần này...').\n"
    "4. If no memory section is relevant, answer normally without fabricating "
    "any citation or stored fact."
)

SECTION_PRIORITIES = {
    "system_policy": 0,
    "user_profile": 1,
    "recent_turns": 2,
    "short_summary": 3,
    "episodes": 4,
    "semantic": 5,
}


def _fmt_profile(profile: dict, facts: list[str]) -> str:
    if not profile and not facts:
        return ""
    lines = [f"- {k}: {v}" for k, v in sorted(profile.items())]
    if facts:
        lines.append("- facts:")
        lines.extend(f"  · {f}" for f in sorted(facts)[:10])
    return "[USER PROFILE]\n" + "\n".join(lines)


def _fmt_episodes(episodes: list[dict]) -> str:
    if not episodes:
        return ""
    lines = []
    for e in episodes[:5]:
        if e.get("type") == "profile_update":
            lines.append(f"- (audit) {e['key']}: {e['old']} → {e['new']}")
        else:
            lines.append(f"- task: {e.get('task','')}; outcome: {e.get('outcome','')}; "
                         f"lesson: {e.get('reflection','')}")
    return "[RELEVANT EPISODES]\n" + "\n".join(lines)


def _fmt_semantic(hits: list[dict]) -> str:
    if not hits:
        return ""
    parts = []
    for h in hits[:5]:
        parts.append(f"[source: {h.get('source','?')}] {h.get('text','')}")
    return "[KNOWLEDGE]\n" + "\n\n".join(parts)


def _fmt_summary(s: str) -> str:
    return f"[CONVERSATION SUMMARY]\n{s}" if s else ""


def _fmt_recent(messages: list[BaseMessage]) -> str:
    if not messages:
        return ""
    lines = [f"{m.type.upper()}: {m.content}" for m in messages]
    return "[RECENT TURNS]\n" + "\n".join(lines)


def _truncate_to_tokens(text: str, max_tokens: int) -> str:
    lines = text.split("\n")
    out = []
    for line in lines:
        candidate = "\n".join(out + [line])
        if count_tokens(candidate) > max_tokens:
            break
        out.append(line)
    return "\n".join(out)


def build_prompt(
    state: MemoryState, current_user_input: str, budget: int
) -> tuple[SystemMessage, int]:
    profile = _fmt_profile(state.get("user_profile", {}), state.get("user_facts", []))
    recent = _fmt_recent(state.get("messages", []))
    summary = _fmt_summary(state.get("short_summary", ""))
    episodes = _fmt_episodes(state.get("episodes", []))
    semantic = _fmt_semantic(state.get("semantic_hits", []))
    policy = "[SYSTEM / POLICY]\n" + POLICY

    sections: list[tuple[str, str, int | None]] = [
        ("system_policy", policy, None),
        ("user_profile", profile, 800),
        ("recent_turns", recent, 4000),
        ("short_summary", summary, 600),
        ("episodes", episodes, 1500),
        ("semantic", semantic, 1500),
    ]

    capped: list[tuple[str, str]] = []
    for name, text, cap in sections:
        if cap and text and count_tokens(text) > cap:
            text = _truncate_to_tokens(text, cap)
        capped.append((name, text))

    eviction_order = sorted(
        [n for n, _ in capped if n != "system_policy"],
        key=lambda n: SECTION_PRIORITIES[n],
        reverse=True,
    )
    text_by = {n: t for n, t in capped}
    while True:
        joined = "\n\n".join(text_by[n] for n, _ in capped if text_by.get(n))
        used = count_tokens(joined) + count_tokens(current_user_input)
        if used <= budget:
            break
        evicted = False
        for name in eviction_order:
            if text_by.get(name):
                text_by[name] = ""
                evicted = True
                break
        if not evicted:
            break

    body = "\n\n".join(text_by[n] for n, _ in capped if text_by.get(n))
    remaining = budget - count_tokens(body) - count_tokens(current_user_input)
    return SystemMessage(content=body), max(remaining, 0)

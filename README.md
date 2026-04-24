# Multi-Memory Agent (Lab #17)

LangGraph agent with all four cognitive memory types:

- **Short-term** — sliding window + LLM summary (`agent/memory/short_term.py`)
- **Long-term profile** — Redis Hash / Set / List with TTLs (`agent/memory/long_term.py`)
- **Episodic** — append-only JSONL + Chroma similarity search (`agent/memory/episodic.py`)
- **Semantic** — shared Chroma KB seeded from `data/kb_*.md` (`agent/memory/semantic.py`)

See `docs/superpowers/specs/2026-04-24-multi-memory-agent-design.md` for
the full design spec and `docs/superpowers/plans/2026-04-24-multi-memory-agent.md`
for the step-by-step implementation plan.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d redis
# .env must contain OPENAI_API_KEY (and optionally OPENAI_MODEL, REDIS_URL)
python scripts/seed_kb.py
```

## Use

```bash
python -m agent.chat              # interactive REPL
python -m benchmark.runner        # produces BENCHMARK.md
python scripts/render_graph.py    # writes docs/graph.png + docs/graph.mmd
pytest -q                         # full test suite
```

Chat commands: `/end`, `/forget`, `/state`.

## Architecture

```
START → retrieve_memory → build_prompt → llm → extract_facts → save_memory → END
```

- `retrieve_memory` fans out to Redis + episodic Chroma + semantic Chroma in
  parallel.
- `build_prompt` compacts short-term (sliding window + LLM summary), then
  assembles a sectioned system prompt with `tiktoken`-based priority
  trimming (semantic evicts first, system policy never trims).
- `extract_facts` uses Pydantic `with_structured_output` with
  retry-then-fallback. Silent omissions are logged; they never crash the
  chat loop.
- `save_memory` writes only on completed turns (slide rule: "persist after
  task completion"). Profile conflicts auto-create episodic audit entries
  so the agent can reason about why a preference changed.

## Project layout

```
agent/                 graph, memory backends, CLI
├── state.py           MemoryState TypedDict
├── graph.py           LangGraph nodes + build_graph
├── prompt.py          system-prompt builder + priority trim
├── extraction.py      Pydantic schema + retry wrapper
├── summarizer.py      LLM summarizer for short-term
├── orchestrator.py    Agent class (send, forget)
├── chat.py            CLI entry: python -m agent.chat
├── tokens.py          tiktoken-based count_tokens
├── config.py          env + constants
└── memory/
    ├── base.py        BaseMemory Protocol
    ├── short_term.py
    ├── long_term.py
    ├── episodic.py
    └── semantic.py

benchmark/             scenarios, runner, judge
├── scenarios.py       10 multi-turn scenarios
├── runner.py          python -m benchmark.runner → BENCHMARK.md
└── judge.py           LLM-as-judge

data/                  kb_python.md, kb_dietary.md (seeded into Chroma)
scripts/               seed_kb.py, render_graph.py
tests/                 pytest suite (includes rubric-mandatory conflict test)
```

## Rubric deliverables

- Full 4-memory stack with clear interfaces → `agent/memory/*`.
- LangGraph state/router + prompt injection → `agent/state.py`, `agent/graph.py`,
  `agent/prompt.py`.
- Save/update + conflict handling → `LongTermProfile.save` in
  `agent/memory/long_term.py` + rubric-mandatory integration test in
  `tests/test_conflict.py`.
- Benchmark 10 multi-turn conversations → `benchmark/` + `BENCHMARK.md`.
- Privacy/limitations reflection → `REFLECTION.md`.
- Graph flow demo → `docs/graph.png` (and `docs/graph.mmd`).

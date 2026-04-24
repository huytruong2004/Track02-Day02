"""Render the compiled LangGraph to docs/graph.png — the 'graph flow demo' bonus."""
import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.graph import build_graph


def main():
    backends = {n: MagicMock() for n in ("long_term", "episodic", "semantic")}
    llm = MagicMock()
    struct = MagicMock()
    g = build_graph(backends=backends, llm=llm, structured_llm=struct)
    out_dir = Path("docs")
    out_dir.mkdir(parents=True, exist_ok=True)

    mermaid_src = g.get_graph().draw_mermaid()
    mmd = out_dir / "graph.mmd"
    mmd.write_text(mermaid_src, encoding="utf-8")
    print(f"wrote {mmd}")

    try:
        png = g.get_graph().draw_mermaid_png(max_retries=3, retry_delay=2.0)
        out = out_dir / "graph.png"
        out.write_bytes(png)
        print(f"wrote {out}")
    except Exception as e:
        print(f"skipped PNG (requires internet): {e}")


if __name__ == "__main__":
    main()

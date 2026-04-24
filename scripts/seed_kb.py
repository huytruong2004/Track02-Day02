"""Seed the shared KB collection from data/kb_*.md files."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.memory.semantic import SemanticMemory


def chunk_markdown(text: str, source: str) -> list[dict]:
    chunks = []
    for block in re.split(r"\n## ", text):
        block = block.strip()
        if not block:
            continue
        first_nl = block.find("\n")
        if first_nl < 0:
            continue
        title = block[:first_nl].lstrip("# ").strip()
        body = block[first_nl + 1:].strip()
        if not body:
            continue
        chunks.append({
            "text": f"{title}\n{body}",
            "source": source,
            "topic": title,
        })
    return chunks


def main():
    sm = SemanticMemory()
    total = 0
    for path in sorted(Path("data").glob("kb_*.md")):
        text = path.read_text(encoding="utf-8")
        chunks = chunk_markdown(text, source=path.name)
        n = sm.ingest_chunks(chunks)
        print(f"  ingested {n:>3} chunks from {path.name}")
        total += n
    print(f"Done. {total} chunks total in '{sm.collection_name}'.")


if __name__ == "__main__":
    main()

"""Semantic memory: shared KB stored in Chroma."""
import time
import uuid
import chromadb
from chromadb.config import Settings
from agent.config import CHROMA_PATH, KB_COLLECTION


class SemanticMemory:
    def __init__(self, chroma_path: str = CHROMA_PATH, collection_name: str = KB_COLLECTION):
        self.client = chromadb.PersistentClient(
            path=chroma_path, settings=Settings(anonymized_telemetry=False)
        )
        self.collection_name = collection_name
        self.col = self.client.get_or_create_collection(collection_name)

    def ingest_chunks(self, chunks: list[dict]) -> int:
        ids, docs, metas = [], [], []
        for ch in chunks:
            ids.append(str(uuid.uuid4()))
            docs.append(ch["text"])
            metas.append({
                "source": ch.get("source", "unknown"),
                "topic": ch.get("topic", ""),
                "ts": time.time(),
            })
        if ids:
            self.col.upsert(ids=ids, documents=docs, metadatas=metas)
        return len(ids)

    def retrieve(self, query: str, *, user_id: str, k: int = 3) -> list[dict]:
        try:
            res = self.col.query(query_texts=[query], n_results=k)
        except Exception:
            return []
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        out = []
        for d, m, dist in zip(docs, metas, dists):
            out.append({
                "text": d,
                "source": m.get("source", ""),
                "topic": m.get("topic", ""),
                "score": 1.0 - float(dist),
            })
        return out

    def save(self, item: dict, *, user_id: str) -> None:
        if item.get("confidence", 0) < 0.7 or not item.get("text"):
            return
        self.col.upsert(
            ids=[str(uuid.uuid4())],
            documents=[item["text"]],
            metadatas=[{
                "source": "agent_discovered",
                "topic": item.get("topic", ""),
                "confidence": item["confidence"],
                "ts": time.time(),
            }],
        )

    def delete_user(self, user_id: str) -> int:
        return 0

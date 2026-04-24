"""Episodic memory: append-only JSONL + Chroma collection for similarity recall."""
import json
import time
import uuid
from pathlib import Path
import chromadb
from chromadb.config import Settings
from agent.config import EPISODIC_DIR, CHROMA_PATH, EPISODIC_COLLECTION_TPL


class EpisodicMemory:
    def __init__(self, episodic_dir: str = EPISODIC_DIR, chroma_path: str = CHROMA_PATH):
        self.episodic_dir = Path(episodic_dir)
        self.episodic_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=chroma_path, settings=Settings(anonymized_telemetry=False)
        )

    def _jsonl_path(self, uid: str) -> Path:
        return self.episodic_dir / f"episodes_{uid}.jsonl"

    def _collection(self, uid: str):
        return self.client.get_or_create_collection(EPISODIC_COLLECTION_TPL.format(user_id=uid))

    def _embed_text(self, item: dict) -> str:
        if item.get("type") == "profile_update":
            return f"profile update key={item.get('key')} old={item.get('old')} new={item.get('new')}"
        return f"{item.get('task','')} :: {item.get('outcome','')}"

    def save(self, item: dict, *, user_id: str) -> None:
        item = dict(item)
        item.setdefault("id", str(uuid.uuid4()))
        item.setdefault("ts", time.time())
        item.setdefault("importance", 0.5)
        with self._jsonl_path(user_id).open("a") as f:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
        col = self._collection(user_id)
        col.upsert(
            ids=[item["id"]],
            documents=[self._embed_text(item)],
            metadatas=[{"ts": item["ts"], "importance": item["importance"],
                        "type": item.get("type", "task")}],
        )

    def retrieve(self, query: str, *, user_id: str, k: int = 3) -> list[dict]:
        path = self._jsonl_path(user_id)
        if not path.exists():
            return []
        col = self._collection(user_id)
        try:
            res = col.query(query_texts=[query], n_results=k)
        except Exception:
            return []
        ids = res.get("ids", [[]])[0]
        if not ids:
            return []
        all_items = {}
        with path.open() as f:
            for line in f:
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                all_items[obj["id"]] = obj
        return [all_items[i] for i in ids if i in all_items]

    def delete_user(self, user_id: str) -> int:
        deleted = 0
        path = self._jsonl_path(user_id)
        if path.exists():
            path.unlink()
            deleted += 1
        try:
            self.client.delete_collection(EPISODIC_COLLECTION_TPL.format(user_id=user_id))
            deleted += 1
        except Exception:
            pass
        return deleted

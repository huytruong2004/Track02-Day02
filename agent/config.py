"""Central config: env loading, constants."""
import os
from dotenv import load_dotenv

load_dotenv()

USER_ID = "demo_user"
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-nano-2026-03-17")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")
EPISODIC_DIR = os.getenv("EPISODIC_DIR", "./data")
MEMORY_BUDGET = int(os.getenv("MEMORY_BUDGET", "12000"))

TTL_PROFILE_DAYS = 90
TTL_FACTS_DAYS = 30
TTL_SESSIONS_DAYS = 7

KB_COLLECTION = "kb_main"
EPISODIC_COLLECTION_TPL = "episodes_{user_id}"

"""LLM-based extraction with structured output + retry-then-fallback."""
import logging
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage

logger = logging.getLogger(__name__)

EXTRACTION_PROMPT = """You read the latest user message and assistant reply, then extract:
- profile_updates: scalar facts about the user (name, language, allergy, diet, ...).
  Only include keys whose value the user clearly stated or corrected THIS turn.
- new_facts: free-form facts that don't fit a scalar key (max 3).
- episode: if the turn closed a task (debug solved, decision made, recipe given),
  fill {{task, trajectory, outcome, reflection, importance: 0..1}}. Otherwise null.

Return strict JSON matching the schema.

USER: {user_text}
ASSISTANT: {assistant_text}
"""


class Episode(BaseModel):
    task: str
    trajectory: str = ""
    outcome: str
    reflection: str = ""
    importance: float = Field(ge=0, le=1, default=0.5)


class Extraction(BaseModel):
    profile_updates: dict[str, str] = Field(default_factory=dict)
    new_facts: list[str] = Field(default_factory=list)
    episode: Episode | None = None


def extract_with_retry(structured_llm, *, user_text: str, assistant_text: str) -> Extraction:
    """Call a `with_structured_output(Extraction)` runnable, retry once on error."""
    msg = HumanMessage(content=EXTRACTION_PROMPT.format(
        user_text=user_text, assistant_text=assistant_text
    ))
    for attempt in (1, 2):
        try:
            return structured_llm.invoke([msg])
        except Exception as e:
            logger.warning("extraction attempt %d failed: %s", attempt, e)
    return Extraction()


def make_structured_llm(llm):
    """Wrap a ChatOpenAI (or any chat model) in structured-output mode.

    Uses `method="function_calling"` instead of the default JSON-schema strict
    mode. Strict mode requires every property to be in `required`, which
    conflicts with our optional fields (`profile_updates`, `new_facts`,
    `episode`). Function-calling allows optional fields and still returns
    validated Pydantic objects.
    """
    return llm.with_structured_output(Extraction, method="function_calling")

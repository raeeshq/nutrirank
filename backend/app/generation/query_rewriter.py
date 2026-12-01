from collections.abc import Sequence
from pathlib import Path

from anthropic import Anthropic

from app.core.config import settings
from app.database.models import Message

REWRITER_SYSTEM_PROMPT = (
    (Path(__file__).parent / "prompts" / "rewriter.md")
    .read_text(encoding="utf-8")
    .strip()
)


class QueryRewriter:
    """Turn a follow-up question into a search query that makes sense on its own."""

    def __init__(self, anthropic: Anthropic) -> None:
        self._anthropic = anthropic

    def rewrite(self, query: str, history: Sequence[Message]) -> str:
        """Return the query rewritten with the conversation so far, or unchanged if there is none."""
        if not history:
            return query
        transcript = "\n\n".join(f"{m.role}: {m.content}" for m in history)
        response = self._anthropic.messages.create(
            model=settings.anthropic.llm_model,
            max_tokens=settings.anthropic.max_tokens,
            output_config={"effort": settings.anthropic.effort},
            system=REWRITER_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"<conversation>\n{transcript}\n</conversation>\n\n"
                        f"<question>{query}</question>"
                    ),
                }
            ],
        )
        text = "".join(b.text for b in response.content if b.type == "text")
        return text.strip() or query

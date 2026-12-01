from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

from anthropic import Anthropic

from app.core.config import settings
from app.database.models import Message
from app.retrieval.schemas import RerankResult

GENERATOR_SYSTEM_PROMPT = (
    (Path(__file__).parent / "prompts" / "generator.md")
    .read_text(encoding="utf-8")
    .strip()
)


class RefusalError(Exception):
    """The model declined to answer, so any text already streamed is incomplete."""


class Generator:
    """Answer questions with a Claude model, grounded in retrieved documents."""

    def __init__(self, anthropic: Anthropic) -> None:
        self._anthropic = anthropic

    def stream(
        self,
        query: str,
        results: list[RerankResult],
        history: Sequence[Message],
    ) -> Iterator[str]:
        """Yield the answer text as it is generated, with `history` as the conversation so far.

        Raises RefusalError if the model declines, possibly after some text was yielded.
        """
        request = _api_request(query, results, history)
        with self._anthropic.messages.stream(**request) as stream:
            yield from stream.text_stream
            if stream.get_final_message().stop_reason == "refusal":
                raise RefusalError


def _api_request(
    query: str, results: list[RerankResult], history: Sequence[Message]
) -> dict[str, Any]:
    """Build the Messages API arguments: the earlier messages, then the results as
    XML-tagged documents followed by the query.
    """
    documents = "\n".join(
        f'<document index="{index}">\n'
        f"<source>{r.title}</source>\n"
        f"<document_content>\n{r.text}\n</document_content>\n"
        "</document>"
        for index, r in enumerate(results, start=1)
    )
    return {
        "model": settings.anthropic.llm_model,
        "max_tokens": settings.anthropic.max_tokens,
        "output_config": {"effort": settings.anthropic.effort},
        "system": GENERATOR_SYSTEM_PROMPT,
        "messages": [
            *({"role": m.role, "content": m.content} for m in history),
            {
                "role": "user",
                "content": f"<documents>\n{documents}\n</documents>\n\n{query}",
            },
        ],
    }

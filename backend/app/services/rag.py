from collections.abc import Iterator, Sequence

from anthropic import Anthropic
from cohere import ClientV2
from openai import OpenAI

from app.core.config import settings
from app.database.models import Message
from app.database.session import SessionLocal
from app.generation.generator import Generator
from app.generation.query_rewriter import QueryRewriter
from app.retrieval.hybrid_search import HybridSearch
from app.retrieval.reranker import Reranker
from app.retrieval.schemas import RerankResult


class RAGPipeline:
    """Answer a query by searching, reranking and generating with the model."""

    def __init__(
        self,
        rewriter: QueryRewriter,
        search: HybridSearch,
        reranker: Reranker,
        generator: Generator,
    ) -> None:
        self._rewriter = rewriter
        self._search = search
        self._reranker = reranker
        self._generator = generator

    def retrieve(self, query: str) -> list[RerankResult]:
        """Return the documents most relevant to the query, most relevant first."""
        return self._reranker.rerank(query, self._search.search(query))

    def stream(self, query: str, history: Sequence[Message]) -> Iterator[str]:
        """Yield the answer text as it is generated, with `history` as the conversation so far.

        A follow-up question is searched for as a standalone query, so that words like
        "it" find the documents they refer to.

        Raises RefusalError if the model declines, possibly after some text was yielded.
        """
        results = self.retrieve(self._rewriter.rewrite(query, history))
        yield from self._generator.stream(query, results, history)


def build_pipeline() -> RAGPipeline:
    """Create the pipeline and its API clients from settings."""
    anthropic = Anthropic(
        api_key=settings.anthropic.api_key.get_secret_value(),
        timeout=settings.anthropic.timeout,
        max_retries=settings.anthropic.max_retries,
    )
    openai = OpenAI(
        api_key=settings.openai.api_key.get_secret_value(),
        timeout=settings.openai.timeout,
        max_retries=settings.openai.max_retries,
    )
    cohere = ClientV2(
        api_key=settings.cohere.api_key.get_secret_value(),
        timeout=settings.cohere.timeout,
        max_retries=settings.cohere.max_retries,
    )
    return RAGPipeline(
        QueryRewriter(anthropic),
        HybridSearch(SessionLocal, openai),
        Reranker(cohere),
        Generator(anthropic),
    )

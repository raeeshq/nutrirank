from cohere import ClientV2
from langfuse import observe

from app.core.config import settings
from app.retrieval.schemas import RerankResult, SearchResult


class Reranker:
    """Reorder search results by how relevant Cohere judges them to the query."""

    def __init__(self, cohere: ClientV2) -> None:
        self._cohere = cohere

    @observe(name="rerank")
    def rerank(
        self,
        query: str,
        results: list[SearchResult],
        top_n: int = settings.retrieval.top_n,
    ) -> list[RerankResult]:
        """Return the `top_n` most relevant results, most relevant first."""
        if not results:
            return []
        response = self._cohere.rerank(
            model=settings.cohere.rerank_model,
            query=query,
            documents=[f"title: {r.title}\ntext: {r.text}" for r in results],
            top_n=top_n,
        )
        return [
            RerankResult(
                **results[item.index].model_dump(),
                relevance_score=item.relevance_score,
            )
            for item in response.results
        ]

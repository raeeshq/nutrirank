from pydantic import BaseModel


class SearchResult(BaseModel):
    """One row returned by the hybrid_search Postgres function."""

    id: str
    title: str
    text: str
    score: float
    full_text_rank: int | None
    semantic_rank: int | None


class RerankResult(SearchResult):
    """A search result with the reranker's relevance score for the query."""

    relevance_score: float

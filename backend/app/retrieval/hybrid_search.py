from langfuse import observe
from openai import OpenAI
from pgvector.sqlalchemy import Vector
from sqlalchemy import bindparam, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.retrieval.embeddings import embed_texts
from app.retrieval.schemas import SearchResult

HYBRID_SEARCH_SQL = text(
    "select * from hybrid_search("
    ":query_text, cast(:query_embedding as extensions.vector), :top_k)"
).bindparams(
    bindparam("query_embedding", type_=Vector(settings.openai.embedding_dimensions))
)


class HybridSearch:
    """Rank documents by fusing full-text and semantic matches with RRF."""

    def __init__(self, session_factory: sessionmaker[Session], openai: OpenAI) -> None:
        self._session_factory = session_factory
        self._openai = openai

    @observe(name="hybrid-search", as_type="retriever")
    def search(
        self, query: str, top_k: int = settings.retrieval.top_k
    ) -> list[SearchResult]:
        """Return the `top_k` documents that best match the query, highest score first."""
        [embedding] = embed_texts(self._openai, [query])
        with self._session_factory() as session:
            rows = session.execute(
                HYBRID_SEARCH_SQL,
                {
                    "query_text": query,
                    "query_embedding": embedding,
                    "top_k": top_k,
                },
            ).mappings()
            return [SearchResult.model_validate(row) for row in rows]

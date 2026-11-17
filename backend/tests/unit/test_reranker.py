from types import SimpleNamespace

from app.retrieval.reranker import Reranker
from app.retrieval.schemas import SearchResult


def result(id: str) -> SearchResult:
    return SearchResult(
        id=id, title=id, text="text", score=0.5, full_text_rank=1, semantic_rank=1
    )


class FakeCohere:
    """Returns preset (index, relevance_score) pairs and records each request."""

    def __init__(self, ranking: list[tuple[int, float]]) -> None:
        self.ranking = ranking
        self.requests: list[dict] = []

    def rerank(self, **request):
        self.requests.append(request)
        return SimpleNamespace(
            results=[
                SimpleNamespace(index=index, relevance_score=score)
                for index, score in self.ranking
            ]
        )


def test_no_results_skips_api_call():
    cohere = FakeCohere([])

    assert Reranker(cohere).rerank("query", []) == []
    assert cohere.requests == []


def test_results_are_returned_in_cohere_order():
    cohere = FakeCohere([(2, 0.9), (0, 0.4)])
    results = [result("a"), result("b"), result("c")]

    reranked = Reranker(cohere).rerank("query", results, top_n=2)

    assert [(r.id, r.relevance_score) for r in reranked] == [("c", 0.9), ("a", 0.4)]
    assert cohere.requests[0]["documents"][0] == "title: a\ntext: text"
    assert cohere.requests[0]["top_n"] == 2

from app.database.models import Message
from app.retrieval.schemas import RerankResult, SearchResult
from app.services.rag import RAGPipeline

SEARCHED = [
    SearchResult(
        id="d1", title="T", text="X", score=1.0, full_text_rank=1, semantic_rank=1
    )
]
RERANKED = [RerankResult(**SEARCHED[0].model_dump(), relevance_score=0.9)]


class Recorder:
    """Records the arguments of each call and returns a preset value."""

    def __init__(self, result) -> None:
        self.result = result
        self.calls: list[tuple] = []

    def __call__(self, *args):
        self.calls.append(args)
        return self.result


class Fake:
    def __init__(self, **methods: Recorder) -> None:
        self.__dict__.update(methods)


def test_searches_rewritten_query_and_answers_original():
    history = [Message(role="user", content="Tell me about coffee")]
    rewriter = Fake(rewrite=Recorder("coffee and sleep"))
    search = Fake(search=Recorder(SEARCHED))
    reranker = Fake(rerank=Recorder(RERANKED))
    generator = Fake(stream=Recorder(iter(["Yes", "."])))
    pipeline = RAGPipeline(rewriter, search, reranker, generator)

    answer = "".join(pipeline.stream("Does it affect sleep?", history))

    assert answer == "Yes."
    assert rewriter.rewrite.calls == [("Does it affect sleep?", history)]
    assert search.search.calls == [("coffee and sleep",)]
    assert reranker.rerank.calls == [("coffee and sleep", SEARCHED)]
    assert generator.stream.calls == [("Does it affect sleep?", RERANKED, history)]

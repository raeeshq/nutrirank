from types import SimpleNamespace

import pytest

from app.database.models import Message
from app.generation.generator import Generator, RefusalError, _api_request
from app.retrieval.schemas import RerankResult

RESULTS = [
    RerankResult(
        id="d1",
        title="Coffee study",
        text="Coffee is fine.",
        score=1.0,
        full_text_rank=1,
        semantic_rank=1,
        relevance_score=0.9,
    )
]
HISTORY = [
    Message(role="user", content="Hi"),
    Message(role="assistant", content="Hello"),
]


class FakeStream:
    def __init__(self, chunks: list[str], stop_reason: str) -> None:
        self.text_stream = iter(chunks)
        self._stop_reason = stop_reason

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        pass

    def get_final_message(self):
        return SimpleNamespace(stop_reason=self._stop_reason)


def fake_anthropic(chunks: list[str], stop_reason: str = "end_turn"):
    stream = FakeStream(chunks, stop_reason)
    return SimpleNamespace(messages=SimpleNamespace(stream=lambda **_: stream))


def test_request_puts_history_before_documents_and_query():
    messages = _api_request("Is coffee ok?", RESULTS, HISTORY)["messages"]

    assert messages[:2] == [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
    ]
    last = messages[-1]
    assert last["role"] == "user"
    assert '<document index="1">\n<source>Coffee study</source>' in last["content"]
    assert last["content"].endswith("</documents>\n\nIs coffee ok?")


def test_stream_yields_answer_text():
    generator = Generator(fake_anthropic(["Yes", "."]))

    assert "".join(generator.stream("q", RESULTS, [])) == "Yes."


def test_stream_raises_on_refusal_after_text():
    generator = Generator(fake_anthropic(["Partial"], stop_reason="refusal"))
    stream = generator.stream("q", RESULTS, [])

    assert next(stream) == "Partial"
    with pytest.raises(RefusalError):
        next(stream)

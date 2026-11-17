from types import SimpleNamespace

from app.database.models import Message
from app.generation.query_rewriter import QueryRewriter

HISTORY = [
    Message(role="user", content="Tell me about coffee"),
    Message(role="assistant", content="Coffee contains caffeine."),
]


class FakeAnthropic:
    """Returns `text` as the model's reply and records each request."""

    def __init__(self, text: str) -> None:
        self.requests: list[dict] = []
        self.messages = SimpleNamespace(create=self._create)
        self._text = text

    def _create(self, **request):
        self.requests.append(request)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self._text)])


def test_query_without_history_is_unchanged():
    anthropic = FakeAnthropic("ignored")

    assert QueryRewriter(anthropic).rewrite("Is coffee healthy?", []) == (
        "Is coffee healthy?"
    )
    assert anthropic.requests == []


def test_follow_up_is_rewritten_with_conversation():
    anthropic = FakeAnthropic("  Does coffee affect sleep?\n")

    result = QueryRewriter(anthropic).rewrite("Does it affect sleep?", HISTORY)

    assert result == "Does coffee affect sleep?"
    prompt = anthropic.requests[0]["messages"][0]["content"]
    assert "user: Tell me about coffee" in prompt
    assert "<question>Does it affect sleep?</question>" in prompt


def test_blank_rewrite_falls_back_to_query():
    anthropic = FakeAnthropic("   ")

    assert QueryRewriter(anthropic).rewrite("Does it?", HISTORY) == "Does it?"

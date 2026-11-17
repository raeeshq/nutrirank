import uuid

import pytest

from app.core.config import settings
from app.database.repositories.chats import ChatNotFoundError
from app.generation.generator import RefusalError
from app.services.chats import REFUSAL_MESSAGE, ChatService

QUERY = "Is coffee healthy?"


def contents(repository, chat_id: uuid.UUID) -> list[tuple[str, str]]:
    return [(m.role, m.content) for m in repository.messages[chat_id]]


def test_answer_is_streamed_and_saved(service: ChatService, repository, user_id):
    chat_id = repository.add_chat(user_id)

    events = list(service.stream_answer(user_id, chat_id, QUERY, [], new_chat=False))

    assert events == [("token", "Hello"), ("token", " world")]
    assert contents(repository, chat_id) == [
        ("user", QUERY),
        ("assistant", "Hello world"),
    ]


def test_refusal_replaces_answer_and_is_saved(
    service: ChatService, repository, pipeline, user_id
):
    chat_id = repository.add_chat(user_id)
    pipeline.error = RefusalError()

    events = list(service.stream_answer(user_id, chat_id, QUERY, [], new_chat=False))

    assert events[-1] == ("refusal", REFUSAL_MESSAGE)
    assert contents(repository, chat_id)[-1] == ("assistant", REFUSAL_MESSAGE)


def test_error_propagates_and_nothing_is_saved(
    service: ChatService, repository, pipeline, user_id
):
    chat_id = repository.add_chat(user_id)
    pipeline.error = RuntimeError("boom")

    with pytest.raises(RuntimeError):
        list(service.stream_answer(user_id, chat_id, QUERY, [], new_chat=False))

    assert repository.messages[chat_id] == []


def test_stopping_early_saves_nothing(service: ChatService, repository, user_id):
    chat_id = repository.add_chat(user_id)

    stream = service.stream_answer(user_id, chat_id, QUERY, [], new_chat=False)
    next(stream)
    stream.close()

    assert repository.messages[chat_id] == []


@pytest.mark.parametrize(
    ("query", "title"),
    [
        ("  What   is\n fibre? ", "What is fibre?"),
        ("x" * 150, "x" * 100),
    ],
)
def test_new_chat_is_created_with_title(
    service: ChatService, repository, user_id, query, title
):
    chat_id = uuid.uuid4()

    list(service.stream_answer(user_id, chat_id, query, [], new_chat=True))

    assert repository.chats[chat_id].title == title
    assert repository.chats[chat_id].user_id == user_id


def test_history_is_limited_to_latest_exchanges(
    service: ChatService, repository, user_id, monkeypatch
):
    monkeypatch.setattr(settings.chat, "history_exchanges", 1)
    chat_id = repository.add_chat(user_id, messages=["q1", "a1", "q2", "a2"])

    history = service.get_history(user_id, chat_id, new_chat=False)

    assert [m.content for m in history] == ["q2", "a2"]


def test_history_of_new_chat_is_empty(service: ChatService, user_id):
    assert service.get_history(user_id, uuid.uuid4(), new_chat=True) == []


def test_new_chat_cannot_reuse_another_users_id(
    service: ChatService, repository, user_id
):
    chat_id = repository.add_chat(uuid.uuid4())

    with pytest.raises(ChatNotFoundError):
        service.get_history(user_id, chat_id, new_chat=True)


def test_history_of_missing_chat_raises(service: ChatService, user_id):
    with pytest.raises(ChatNotFoundError):
        service.get_history(user_id, uuid.uuid4(), new_chat=False)

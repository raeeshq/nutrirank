import json
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user_id
from app.api.routes.chats import ERROR_MESSAGE
from app.generation.generator import RefusalError
from app.main import app
from app.services.chats import REFUSAL_MESSAGE


def sse_events(response: httpx.Response) -> list[tuple[str, str]]:
    """Parse a server-sent event stream into (event, data) pairs."""
    events = []
    for block in response.text.strip().split("\n\n"):
        fields = dict(
            line.split(": ", 1) for line in block.splitlines() if ": " in line
        )
        if "data" in fields:
            events.append((fields.get("event", "message"), json.loads(fields["data"])))
    return events


def send(client: TestClient, chat_id: uuid.UUID, query="Is coffee ok?", **body):
    return client.post(f"/chats/{chat_id}/messages", json={"query": query, **body})


def test_lists_only_the_users_chats(client, repository, user_id) -> None:
    chat_id = repository.add_chat(user_id, title="Mine")
    repository.add_chat(uuid.uuid4(), title="Theirs")

    response = client.get("/chats")

    assert response.status_code == 200
    assert [(c["id"], c["title"]) for c in response.json()] == [(str(chat_id), "Mine")]


def test_lists_messages_oldest_first(client, repository, user_id) -> None:
    chat_id = repository.add_chat(user_id, messages=["q", "a"])

    response = client.get(f"/chats/{chat_id}/messages")

    assert response.status_code == 200
    assert [(m["role"], m["content"]) for m in response.json()] == [
        ("user", "q"),
        ("assistant", "a"),
    ]


def test_other_users_chat_is_not_found(client, repository) -> None:
    chat_id = repository.add_chat(uuid.uuid4())

    response = client.get(f"/chats/{chat_id}/messages")

    assert response.status_code == 404
    assert response.json() == {"detail": "Chat not found"}


def test_deletes_chat(client, repository, user_id) -> None:
    chat_id = repository.add_chat(user_id)

    response = client.delete(f"/chats/{chat_id}")

    assert response.status_code == 204
    assert chat_id not in repository.chats


def test_deleting_unknown_chat_is_not_found(client) -> None:
    assert client.delete(f"/chats/{uuid.uuid4()}").status_code == 404


def test_streams_answer_and_saves_it(client, repository, user_id) -> None:
    chat_id = repository.add_chat(user_id)

    response = send(client, chat_id)

    assert response.status_code == 200
    assert sse_events(response) == [("token", "Hello"), ("token", " world")]
    assert [m.content for m in repository.messages[chat_id]] == [
        "Is coffee ok?",
        "Hello world",
    ]


def test_first_message_creates_new_chat(client, repository, user_id) -> None:
    chat_id = uuid.uuid4()

    response = send(client, chat_id, new_chat=True)

    assert response.status_code == 200
    assert repository.chats[chat_id].user_id == user_id


def test_unknown_chat_is_not_found_before_streaming(client, pipeline) -> None:
    response = send(client, uuid.uuid4())

    assert response.status_code == 404
    assert pipeline.calls == []


def test_refusal_is_streamed(client, repository, pipeline, user_id) -> None:
    chat_id = repository.add_chat(user_id)
    pipeline.error = RefusalError()

    response = send(client, chat_id)

    assert sse_events(response)[-1] == ("refusal", REFUSAL_MESSAGE)


def test_pipeline_error_streams_error_and_saves_nothing(
    client, repository, pipeline, user_id
) -> None:
    chat_id = repository.add_chat(user_id)
    pipeline.error = RuntimeError("boom")

    response = send(client, chat_id)

    assert sse_events(response)[-1] == ("error", ERROR_MESSAGE)
    assert repository.messages[chat_id] == []


@pytest.mark.parametrize("query", ["", "   "])
def test_rejects_blank_query(client, repository, user_id, query) -> None:
    chat_id = repository.add_chat(user_id)

    assert send(client, chat_id, query).status_code == 422


def test_requires_a_token(client) -> None:
    del app.dependency_overrides[get_current_user_id]

    assert client.get("/chats").status_code == 401

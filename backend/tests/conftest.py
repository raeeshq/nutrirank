"""Shared test setup.

`app.core.config` builds its settings at import time, so dummy values are set here
before anything imports `app`. Real environment variables and `.env` entries are
overridden, so tests never touch a real database, Supabase, LLM provider or Langfuse.
"""

import os

os.environ.update(
    {
        "ENVIRONMENT": "development",
        "DATABASE_URL": "postgresql+psycopg://test:test@localhost:5432/test",
        "SUPABASE_URL": "http://localhost",
        "SUPABASE_PUBLISHABLE_KEY": "test",
        "OPENAI_API_KEY": "test",
        "ANTHROPIC_API_KEY": "test",
        "COHERE_API_KEY": "test",
        "LANGFUSE_PUBLIC_KEY": "test",
        "LANGFUSE_SECRET_KEY": "test",
        "LANGFUSE_BASE_URL": "http://localhost",
        "LANGFUSE_TRACING_ENABLED": "false",
    }
)

import uuid
from collections.abc import Iterable, Iterator, Sequence
from datetime import UTC, datetime
from itertools import count

import pytest

from app.database.models import Chat, Message
from app.database.repositories.chats import ChatNotFoundError
from app.services.chats import ChatService


class FakeChatRepository:
    """In-memory stand-in for ChatRepository, with the same ownership rules."""

    def __init__(self) -> None:
        self.chats: dict[uuid.UUID, Chat] = {}
        self.messages: dict[uuid.UUID, list[Message]] = {}
        self._ids = count(1)

    def add_chat(
        self, user_id: uuid.UUID, title: str = "Chat", messages: Iterable[str] = ()
    ) -> uuid.UUID:
        """Seed a chat; `messages` alternate user and assistant, starting with user."""
        chat_id = uuid.uuid4()
        self.chats[chat_id] = Chat(
            id=chat_id, user_id=user_id, title=title, updated_at=datetime.now(UTC)
        )
        self.messages[chat_id] = []
        for i, content in enumerate(messages):
            self._append(chat_id, "user" if i % 2 == 0 else "assistant", content)
        return chat_id

    def _append(self, chat_id: uuid.UUID, role: str, content: str) -> None:
        self.messages[chat_id].append(
            Message(id=next(self._ids), chat_id=chat_id, role=role, content=content)
        )

    def _owned(self, user_id: uuid.UUID, chat_id: uuid.UUID) -> Chat:
        chat = self.chats.get(chat_id)
        if chat is None or chat.user_id != user_id:
            raise ChatNotFoundError
        return chat

    def chat_exists(self, chat_id: uuid.UUID) -> bool:
        return chat_id in self.chats

    def list_chats(self, user_id: uuid.UUID) -> list[Chat]:
        owned = [chat for chat in self.chats.values() if chat.user_id == user_id]
        return sorted(owned, key=lambda chat: chat.updated_at, reverse=True)

    def list_messages(
        self, user_id: uuid.UUID, chat_id: uuid.UUID, limit: int | None = None
    ) -> list[Message]:
        self._owned(user_id, chat_id)
        messages = self.messages[chat_id]
        return list(messages[-limit:] if limit else messages)

    def save_messages(
        self,
        user_id: uuid.UUID,
        chat_id: uuid.UUID,
        query: str,
        answer: str,
        *,
        create: bool,
        title: str,
    ) -> None:
        if create and chat_id not in self.chats:
            self.chats[chat_id] = Chat(id=chat_id, user_id=user_id, title=title)
            self.messages[chat_id] = []
        chat = self._owned(user_id, chat_id)
        chat.updated_at = datetime.now(UTC)
        self._append(chat_id, "user", query)
        self._append(chat_id, "assistant", answer)

    def delete_chat(self, user_id: uuid.UUID, chat_id: uuid.UUID) -> None:
        self._owned(user_id, chat_id)
        del self.chats[chat_id]
        del self.messages[chat_id]


class FakePipeline:
    """Stand-in for RAGPipeline that streams preset chunks, then optionally raises."""

    def __init__(self) -> None:
        self.chunks = ["Hello", " world"]
        self.error: Exception | None = None
        self.calls: list[tuple[str, list[Message]]] = []

    def stream(self, query: str, history: Sequence[Message]) -> Iterator[str]:
        self.calls.append((query, list(history)))
        yield from self.chunks
        if self.error is not None:
            raise self.error


@pytest.fixture
def user_id() -> uuid.UUID:
    return uuid.UUID("00000000-0000-0000-0000-000000000001")


@pytest.fixture
def repository() -> FakeChatRepository:
    return FakeChatRepository()


@pytest.fixture
def pipeline() -> FakePipeline:
    return FakePipeline()


@pytest.fixture
def service(repository: FakeChatRepository, pipeline: FakePipeline) -> ChatService:
    return ChatService(repository, pipeline)

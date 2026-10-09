import uuid

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import Chat, Message


class ChatNotFoundError(Exception):
    """The user has no such chat."""


class ChatRepository:
    """Save and load chats, only ever touching the given user's own."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def chat_exists(self, chat_id: uuid.UUID) -> bool:
        """Return whether any user has a chat with this id."""
        with self._session_factory() as session:
            return session.scalar(select(Chat.id).where(Chat.id == chat_id)) is not None

    def list_chats(self, user_id: uuid.UUID) -> list[Chat]:
        """Return the user's chats, most recently active first."""
        stmt = (
            select(Chat).where(Chat.user_id == user_id).order_by(Chat.updated_at.desc())
        )
        with self._session_factory() as session:
            return list(session.scalars(stmt))

    def list_messages(
        self, user_id: uuid.UUID, chat_id: uuid.UUID, limit: int | None = None
    ) -> list[Message]:
        """Return the chat's messages oldest first.

        With `limit`, only the latest `limit` messages are returned.
        Raises ChatNotFoundError if the user has no such chat.
        """
        owned = select(Chat.id).where(Chat.id == chat_id, Chat.user_id == user_id)
        latest = (
            select(Message)
            .where(Message.chat_id == chat_id)
            .order_by(Message.id.desc())
            .limit(limit)
        )
        with self._session_factory() as session:
            if session.scalar(owned) is None:
                raise ChatNotFoundError
            return list(reversed(session.scalars(latest).all()))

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
        """Save a question and its answer as messages, first creating the chat if `create`.

        `title` is only used when the chat is created.

        Raises ChatNotFoundError if the chat belongs to another user, or if it doesn't
        exist (for example, it was deleted while answering) and `create` is False.
        """
        if create:
            touch = (
                insert(Chat)
                .values(id=chat_id, user_id=user_id, title=title)
                .on_conflict_do_update(
                    index_elements=[Chat.id],
                    set_={"updated_at": func.now()},
                    where=Chat.user_id == user_id,
                )
                .returning(Chat.id)
            )
        else:
            touch = (
                update(Chat)
                .where(Chat.id == chat_id, Chat.user_id == user_id)
                .values(updated_at=func.now())
                .returning(Chat.id)
            )
        with self._session_factory.begin() as session:
            if session.scalar(touch) is None:
                raise ChatNotFoundError
            session.add_all(
                [
                    Message(chat_id=chat_id, role="user", content=query),
                    Message(
                        chat_id=chat_id,
                        role="assistant",
                        content=answer,
                    ),
                ]
            )

    def delete_chat(self, user_id: uuid.UUID, chat_id: uuid.UUID) -> None:
        """Delete the chat and its messages. Raises ChatNotFoundError if the user has no such chat."""
        stmt = (
            delete(Chat)
            .where(Chat.id == chat_id, Chat.user_id == user_id)
            .returning(Chat.id)
        )
        with self._session_factory.begin() as session:
            if session.scalar(stmt) is None:
                raise ChatNotFoundError

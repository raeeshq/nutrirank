import logging
import uuid
from collections.abc import Iterator
from typing import Literal

from langfuse import get_client, observe, propagate_attributes

from app.core.config import settings
from app.database.models import Chat, Message
from app.database.repositories.chats import ChatNotFoundError, ChatRepository
from app.generation.generator import RefusalError
from app.services.rag import RAGPipeline

REFUSAL_MESSAGE = "Sorry, I can't help with that request."
TITLE_LENGTH = 100

logger = logging.getLogger(__name__)

AnswerEvent = tuple[Literal["token", "refusal"], str]


class ChatService:
    """Run the user's chats: list, read, delete, and answer questions with the chat as context."""

    def __init__(self, repository: ChatRepository, pipeline: RAGPipeline) -> None:
        self._repository = repository
        self._pipeline = pipeline

    def list_chats(self, user_id: uuid.UUID) -> list[Chat]:
        """Return the user's chats, most recently active first."""
        return self._repository.list_chats(user_id)

    def list_messages(self, user_id: uuid.UUID, chat_id: uuid.UUID) -> list[Message]:
        """Return the chat's messages oldest first. Raises ChatNotFoundError if the user has no such chat."""
        return self._repository.list_messages(user_id, chat_id)

    def delete_chat(self, user_id: uuid.UUID, chat_id: uuid.UUID) -> None:
        """Delete the chat and its messages. Raises ChatNotFoundError if the user has no such chat."""
        self._repository.delete_chat(user_id, chat_id)

    def get_history(
        self, user_id: uuid.UUID, chat_id: uuid.UUID, new_chat: bool
    ) -> list[Message]:
        """Return the chat's latest messages for use as context.

        - Existing chat: its most recent messages.
        - New chat (`new_chat` set and the id is unused): an empty list.
        - Otherwise: raises ChatNotFoundError.
        """
        limit = settings.chat.history_exchanges * 2
        try:
            return self._repository.list_messages(user_id, chat_id, limit=limit)
        except ChatNotFoundError:
            if not new_chat or self._repository.chat_exists(chat_id):
                raise
            return []

    @observe(name="chat-answer", capture_input=False, capture_output=False)
    def stream_answer(
        self,
        user_id: uuid.UUID,
        chat_id: uuid.UUID,
        query: str,
        history: list[Message],
        *,
        new_chat: bool,
    ) -> Iterator[AnswerEvent]:
        """Stream the answer, then save the question and answer.

        - Success: yields `("token", text)` events; both are saved.
        - Refusal: one `("refusal", text)` event replaces the answer so far and is saved.
        - Caller stops early or an error is raised: nothing is saved.
        - Chat deleted while answering: raises ChatNotFoundError.

        The first message of a `new_chat` creates the chat with the given id.

        Each answer is one Langfuse trace, grouped into a session per chat.
        """
        with propagate_attributes(user_id=str(user_id), session_id=str(chat_id)):
            answer = ""
            try:
                for chunk in self._pipeline.stream(query, history):
                    answer += chunk
                    yield "token", chunk
            except RefusalError:
                logger.warning("Model refused to answer in chat %s", chat_id)
                answer = REFUSAL_MESSAGE
                yield "refusal", REFUSAL_MESSAGE
            get_client().update_current_span(input=query, output=answer)
            self._repository.save_messages(
                user_id,
                chat_id,
                query,
                answer,
                create=new_chat,
                title=_chat_title(query),
            )


def _chat_title(query: str) -> str:
    """Name a chat after its first question, kept to one short line."""
    return " ".join(query.split())[:TITLE_LENGTH]

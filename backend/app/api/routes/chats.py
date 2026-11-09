import logging
import uuid
from collections.abc import Iterable
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.api.dependencies import get_chat_service, get_current_user_id
from app.api.schemas import ChatSummary, MessageRequest, MessageResponse
from app.database.models import Chat, Message
from app.database.repositories.chats import ChatNotFoundError
from app.services.chats import ChatService

ERROR_MESSAGE = "Something went wrong while answering. Please try again."
NOT_FOUND_MESSAGE = "This chat no longer exists."

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chats", tags=["chats"])


@router.get("", response_model=list[ChatSummary])
def list_chats(
    user_id: Annotated[uuid.UUID, Depends(get_current_user_id)],
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> list[Chat]:
    """List the user's chats, most recently active first."""
    return service.list_chats(user_id)


@router.get("/{chat_id}/messages", response_model=list[MessageResponse])
def list_messages(
    chat_id: uuid.UUID,
    user_id: Annotated[uuid.UUID, Depends(get_current_user_id)],
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> list[Message]:
    """List a chat's messages, oldest first."""
    return service.list_messages(user_id, chat_id)


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat(
    chat_id: uuid.UUID,
    user_id: Annotated[uuid.UUID, Depends(get_current_user_id)],
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> None:
    """Delete a chat and its messages."""
    service.delete_chat(user_id, chat_id)


def get_history(
    chat_id: uuid.UUID,
    body: MessageRequest,
    user_id: Annotated[uuid.UUID, Depends(get_current_user_id)],
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> list[Message]:
    """Return the chat's latest messages for use as context, or 404.

    Runs as a dependency so the 404 is sent before the answer starts streaming.
    """
    return service.get_history(user_id, chat_id, body.new_chat)


@router.post("/{chat_id}/messages", response_class=EventSourceResponse)
def send_message(
    chat_id: uuid.UUID,
    body: MessageRequest,
    user_id: Annotated[uuid.UUID, Depends(get_current_user_id)],
    history: Annotated[list[Message], Depends(get_history)],
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> Iterable[ServerSentEvent]:
    """Stream an answer to the question as `token` events, using the chat so far as context.

    The first message of a `new_chat` creates the chat with the client's id. The question
    and answer are saved together once the answer is complete.

    How the stream can end:
    - Success: the question and answer are saved.
    - Refusal: one `refusal` event replaces the answer so far, and is saved as the answer.
    - Error (including the chat being deleted mid-answer): one `error` event, nothing saved.
    - Client disconnects (e.g. user pressed Stop): nothing saved.
    """
    try:
        for event, data in service.stream_answer(
            user_id, chat_id, body.query, history, new_chat=body.new_chat
        ):
            yield ServerSentEvent(data=data, event=event)
    except ChatNotFoundError:
        logger.info("Chat %s not found, answer discarded", chat_id)
        yield ServerSentEvent(data=NOT_FOUND_MESSAGE, event="error")
    except Exception:
        logger.exception("Answer stream failed for chat %s", chat_id)
        yield ServerSentEvent(data=ERROR_MESSAGE, event="error")

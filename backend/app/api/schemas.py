import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints


class ChatSummary(BaseModel):
    """A chat's id, title, and last update time."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    updated_at: datetime


class MessageResponse(BaseModel):
    """A message in a chat, from either the user or the assistant."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    role: Literal["user", "assistant"]
    content: str


class MessageRequest(BaseModel):
    """A user's question, optionally starting a new chat."""

    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]
    new_chat: bool = False

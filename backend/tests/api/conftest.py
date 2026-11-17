import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_chat_service, get_current_user_id
from app.main import app
from app.services.chats import ChatService


@pytest.fixture
def client(service: ChatService, user_id: uuid.UUID) -> Iterator[TestClient]:
    """A client that runs the app's lifespan, logged in as `user_id`, with the
    chat service backed by the in-memory repository and fake pipeline."""
    app.dependency_overrides[get_current_user_id] = lambda: user_id
    app.dependency_overrides[get_chat_service] = lambda: service
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()

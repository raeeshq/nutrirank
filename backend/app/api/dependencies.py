import uuid
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWTError
from supabase import AuthError, Client

from app.database.repositories.chats import ChatRepository
from app.database.session import SessionLocal
from app.services.chats import ChatService
from app.services.rag import RAGPipeline


def get_pipeline(request: Request) -> RAGPipeline:
    """Return the shared RAG pipeline that was created when the app started."""
    return request.state.pipeline


PipelineDep = Annotated[RAGPipeline, Depends(get_pipeline)]


def get_chat_service(
    pipeline: PipelineDep,
) -> ChatService:
    """Return a chat service whose repository opens database sessions as needed."""
    return ChatService(ChatRepository(SessionLocal), pipeline)


ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]


def get_current_user_id(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
) -> uuid.UUID:
    """Return the logged-in user's id from their Supabase token, or raise 401 if the token is invalid.

    The token is checked using Supabase's public keys, which are cached so most requests don't need a network call.
    """
    supabase: Client = request.state.supabase
    try:
        response = supabase.auth.get_claims(jwt=credentials.credentials)
        user_id = uuid.UUID(response["claims"]["sub"])
    except (AuthError, ValueError, KeyError, PyJWTError):
        user_id = None
    if user_id is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user_id


CurrentUserId = Annotated[uuid.UUID, Depends(get_current_user_id)]

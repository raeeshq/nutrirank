import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from supabase import create_client

from app.api.routes import chats, health
from app.core.config import settings
from app.core.observability import observability
from app.database.repositories.chats import ChatNotFoundError
from app.database.session import engine
from app.services.rag import build_pipeline

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Set up shared resources on startup and clean them up on shutdown."""
    with observability():
        pipeline = build_pipeline()
        supabase = create_client(
            settings.supabase.url, settings.supabase.publishable_key
        )
        logger.info("Startup complete (environment=%s)", settings.environment)
        try:
            yield {"pipeline": pipeline, "supabase": supabase}
        finally:
            engine.dispose()


app = FastAPI(
    lifespan=lifespan,
    openapi_url="/openapi.json" if settings.environment == "development" else None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors.origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(health.router)
app.include_router(chats.router)


@app.exception_handler(ChatNotFoundError)
async def chat_not_found_handler(
    request: Request, exc: ChatNotFoundError
) -> JSONResponse:
    """Answer 404 whenever the user has no such chat."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": "Chat not found"}
    )

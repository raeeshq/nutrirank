from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class DatabaseSettings(BaseModel):
    """Postgres connection settings."""

    url: SecretStr


class SupabaseSettings(BaseModel):
    """Supabase project URL and publishable key."""

    url: str
    publishable_key: str


class CohereSettings(BaseModel):
    """Cohere client and model used to rerank retrieved chunks."""

    api_key: SecretStr
    rerank_model: str = "rerank-v5.0-fast"
    timeout: float = 10.0
    max_retries: int = 2


class OpenAISettings(BaseModel):
    """OpenAI client and model used to embed queries and documents."""

    api_key: SecretStr
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    timeout: float = 10.0
    max_retries: int = 2


class AnthropicSettings(BaseModel):
    """Anthropic client and model used to rewrite queries and generate responses."""

    api_key: SecretStr
    llm_model: str = "claude-haiku-5-5"
    max_tokens: int = 16000
    effort: Literal["low", "medium", "high", "xhigh", "max"] = "low"
    timeout: float = 20.0
    max_retries: int = 2


class LangfuseSettings(BaseModel):
    """Langfuse project keys and the URL that traces are sent to."""

    public_key: str
    secret_key: SecretStr
    base_url: str


class RetrievalSettings(BaseModel):
    """How many candidates hybrid search returns and how many survive reranking."""

    top_k: int = Field(default=50, ge=1)
    top_n: int = Field(default=5, ge=1)


class ChatSettings(BaseModel):
    """How many of a chat's latest exchanges (question and answer) the model sees."""

    history_exchanges: int = Field(default=5, ge=0)


class CORSSettings(BaseModel):
    """Browser origins allowed to call the API. Never include "*"."""

    origins: list[str] = ["http://localhost:5173"]


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        env_nested_delimiter="_",
        env_nested_max_split=1,
        extra="ignore",
    )

    # The API docs (/docs, /redoc, /openapi.json) are only served in development.
    environment: Literal["development", "production"] = "production"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database: DatabaseSettings
    supabase: SupabaseSettings
    cohere: CohereSettings
    openai: OpenAISettings
    anthropic: AnthropicSettings
    langfuse: LangfuseSettings
    retrieval: RetrievalSettings = RetrievalSettings()
    chat: ChatSettings = ChatSettings()
    cors: CORSSettings = CORSSettings()


settings = Settings()

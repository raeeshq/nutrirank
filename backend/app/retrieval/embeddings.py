from openai import OpenAI

from app.core.config import settings


def embed_texts(client: OpenAI, texts: list[str]) -> list[list[float]]:
    """Turn each text (documents or query) into an embedding, keeping the input order."""
    response = client.embeddings.create(
        input=texts,
        model=settings.openai.embedding_model,
        dimensions=settings.openai.embedding_dimensions,
    )
    ordered = sorted(response.data, key=lambda item: item.index)
    return [item.embedding for item in ordered]

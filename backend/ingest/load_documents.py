import math

from openai import OpenAI
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from tqdm import tqdm

from app.core.config import settings
from app.database.models import Document
from app.database.session import SessionLocal
from app.retrieval.embeddings import embed_texts
from ingest.corpus import batches, embedding_texts, load_corpus

BATCH_SIZE = 100


def upsert_documents(session: Session, rows: list[dict]) -> None:
    """Save rows to the database, replacing rows with the same id."""
    stmt = insert(Document).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Document.id],
        set_={
            "title": stmt.excluded.title,
            "text": stmt.excluded.text,
            "embedding": stmt.excluded.embedding,
        },
    )
    session.execute(stmt)
    session.commit()


def main() -> None:
    """Embed all documents in batches and save them to the database."""
    corpus = load_corpus()
    client = OpenAI(api_key=settings.openai.api_key.get_secret_value())

    with SessionLocal() as session:
        total = math.ceil(len(corpus) / BATCH_SIZE)
        for batch in tqdm(batches(corpus, BATCH_SIZE), total=total):
            embeddings = embed_texts(client, embedding_texts(batch))
            rows = batch.assign(embedding=embeddings).to_dict("records")
            upsert_documents(session, rows)

    print(f"Upserted {len(corpus)} docs -> documents table")


if __name__ == "__main__":
    main()
